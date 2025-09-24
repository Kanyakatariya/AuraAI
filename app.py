from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from datetime import datetime

# Assuming these files exist in your project structure
from data.models.predict import predict_mental_state, analyze_weekly_entries

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --- Flask App & Database Configuration ---
app = Flask(__name__)
# A secure secret key is required for sessions and flash messages.
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "your_strong_secret_key_here")

# MySQL Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:oneness%40123@localhost/mental_health_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# --- ORM Models ---
# These models map directly to your MySQL tables, which you should create first.
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    # Relationships for accessing user-specific data from other tables
    prediction_history = db.relationship('PredictionHistory', backref='user', lazy='dynamic')
    journal_entries = db.relationship('JournalEntry', backref='user', lazy='dynamic')


class PredictionHistory(db.Model):
    __tablename__ = 'prediction_history'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    scores_data_json = db.Column(db.Text, nullable=False)
    prediction_label = db.Column(db.String(40))
    timestamp = db.Column(db.DateTime, server_default=db.func.now())


class JournalEntry(db.Model):
    __tablename__ = 'journal_entries'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    entry_text = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, server_default=db.func.now())


# --- UI/UX and General App Settings (Unchanged from your previous code) ---
FEATURES = [
    'age', 'gender', 'education_level', 'employment_status', 'sleep_hours',
    'physical_activity_hrs', 'social_support_score', 'anxiety_score',
    'depression_score', 'stress_level', 'family_history_mental_illness',
    'chronic_illnesses', 'medication_use', 'therapy', 'meditation',
    'substance_use', 'financial_stress', 'work_stress', 'self_esteem_score',
    'life_satisfaction_score', 'loneliness_score'
]

DROPDOWN_OPTIONS = {
    'gender': ['Male', 'Female', 'Other', 'Non-Binary'],
    'education_level': ['High School', "Bachelor's", "Master's", 'PhD', 'Other'],
    'employment_status': ['Employed', 'Unemployed', 'Student', 'Retired'],
    'medication_use': ['Yes', 'No'],
    'substance_use': ['None', 'Occasional', 'Regular'],
    'family_history_mental_illness': ['Yes', 'No'],
    'chronic_illnesses': ['Yes', 'No'],
    'therapy': ['Yes', 'No'],
    'meditation': ['Yes', 'No']
}

COLOR_PALETTE = {
    'primary': '#222831',
    'secondary': '#393E46',
    'accent': '#948979',
    'highlight': '#DFD0B8',
}


@app.context_processor
def inject_palette():
    return dict(colors=COLOR_PALETTE)


# --- Routes ---

@app.route('/')
def home():

    return render_template('index.html')



# Authentication Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash("Login successful!", "success")
            return redirect(url_for('home'))  # Redirect to the prediction form after successful login
        else:
            flash("Invalid email or password!", "danger")
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash("Username or Email already exists!", "danger")
            return redirect(url_for('signup'))
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash("Signup successful! Please log in.", "success")
        return redirect(url_for('login'))
    return render_template('signup.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('home'))


# Prediction & Dashboard Routes (Protected)
@app.route('/predict')
def predict():
    if 'user_id' not in session:
        flash("Please log in to use this feature.", "warning")
        return redirect(url_for('login'))
    return render_template('predict_form.html', features=FEATURES, dropdowns=DROPDOWN_OPTIONS)


@app.route('/predict-result', methods=['POST'])
def predict_result():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    try:
        user_input = {feature: request.form.get(feature) for feature in FEATURES}
        label, tip, resources, scores_data = predict_mental_state(user_input)

        # Save prediction result to the database for the logged-in user
        new_prediction = PredictionHistory(
            user_id=session['user_id'],
            scores_data_json=json.dumps(scores_data),
            prediction_label=label
        )
        db.session.add(new_prediction)
        db.session.commit()

        session['tip'] = tip
        session['resources'] = resources
        return render_template("predict_result.html", label=label, tip=tip, resources=resources, scores=scores_data)
    except Exception as e:
        return f"❌ Error during prediction: {str(e)}"


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    # Fetch prediction history for the logged-in user
    prediction_history = PredictionHistory.query.filter_by(user_id=user_id).order_by(
        PredictionHistory.timestamp.asc()).all()

    # Process data for charts
    dashboard_data = {
        'labels': [entry.timestamp.strftime('%Y-%m-%d') for entry in prediction_history],
        'stress_scores': [json.loads(entry.scores_data_json).get('stress_level') for entry in prediction_history],
        'anxiety_scores': [json.loads(entry.scores_data_json).get('anxiety_score') for entry in prediction_history],
        'depression_scores': [json.loads(entry.scores_data_json).get('depression_score') for entry in
                              prediction_history],
        'latest_scores': json.loads(prediction_history[-1].scores_data_json) if prediction_history else {}
    }

    return render_template('dashboard.html', dashboard_data=dashboard_data)


# Journal page route
@app.route('/journal_page')
def journal_page():
    if 'user_id' not in session:
        flash("You must be logged in to view your journal.", "warning")
        return redirect(url_for('login'))

    user_entries = JournalEntry.query.filter_by(user_id=session['user_id']).order_by(
        JournalEntry.timestamp.desc()).all()
    return render_template('journal_page.html', entries=user_entries)


# API endpoint for saving journal entries
@app.route('/api/save_journal_entry', methods=['POST'])
def save_journal_entry():
    if 'user_id' not in session:
        return jsonify({"error": "User not authenticated"}), 401

    data = request.json
    entry_text = data.get('entry_text')

    if not entry_text:
        return jsonify({"error": "Entry text cannot be empty."}), 400

    try:
        new_entry = JournalEntry(user_id=session['user_id'], entry_text=entry_text)
        db.session.add(new_entry)
        db.session.commit()
        return jsonify({"message": "Journal entry saved successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Failed to save entry: {str(e)}"}), 500


# Other routes (unchanged)
@app.route('/suggestions')
def suggestions():
    return render_template('suggestions.html')


@app.route('/suggestions_full')
def suggestions_full():
    tip = session.get('tip', "No tip available. Please run a prediction first.")
    resources = session.get('resources', [])
    return render_template('suggestions_full.html', tip=tip, resources=resources)


@app.route('/chatbot')
def chatbot():
    return render_template('chatbot.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message')
    conversation_history = data.get('history', [])

    if not user_message:
        return jsonify({'response': 'Please enter a message.'})

    conversation_history.append({"role": "user", "content": user_message})

    system_prompt = {
        "role": "system",
        "content": "You are a kind, empathetic, and supportive mental wellness assistant. Your goal is to provide helpful, gentle, and general advice. You are not a medical professional, and you should always encourage users to seek help from a qualified healthcare provider for serious issues. Keep your responses concise and supportive."
    }

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[system_prompt] + conversation_history,
            temperature=0.7
        )

        gpt_output = response.choices[0].message.content.strip()
        conversation_history.append({"role": "assistant", "content": gpt_output})

        return jsonify({
            'response': gpt_output,
            'history': conversation_history
        })

    except Exception as e:
        return jsonify({
            'response': f"I'm sorry, I encountered an error: {str(e)}. Please try again.",
            'history': conversation_history
        })


@app.route('/api/weekly_summary', methods=['POST'])
def weekly_summary():
    data = request.json
    weekly_entries = data.get('entries', [])

    if not weekly_entries:
        return jsonify({"error": "No journal entries provided for analysis."}), 400

    analysis = analyze_weekly_entries(weekly_entries)
    return jsonify(analysis)


@app.route('/quick_tips')
def quick_tips():
    return render_template('quick_tips.html')


# --- Main Entry Point ---
if __name__ == '__main__':
    with app.app_context():
        # This will create tables if they don't already exist
        db.create_all()
    app.run(debug=True)
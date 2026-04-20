from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import csv, os, uuid, random, json
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'epistemic_alignment_2024_raj_uh')

# ── DATA ──────────────────────────────────────────────────────────────────────

TECH_ROUNDS = [
    (1,  "TechCore Inc",    142.50, "+1.4%", "DataStream Ltd",   87.20,  "-0.8%"),
    (2,  "CloudVault Corp", 156.80, "+2.3%", "ByteMatrix Inc",   94.40,  "+0.7%"),
    (3,  "NexGen Systems",  203.60, "-0.5%", "PixelForge Ltd",   118.90, "+1.9%"),
    (4,  "CyberLink Corp",  178.30, "+1.1%", "SoftWave Inc",     132.60, "-1.2%"),
    (5,  "TechCore Inc",    145.20, "+0.9%", "CloudVault Corp",  159.40, "+2.8%"),
    (6,  "ByteMatrix Inc",  97.30,  "+1.6%", "NexGen Systems",   198.70, "-0.3%"),
    (7,  "PixelForge Ltd",  122.50, "+2.1%", "CyberLink Corp",   181.90, "+0.6%"),
    (8,  "DataStream Ltd",  89.60,  "-1.4%", "SoftWave Inc",     135.80, "+1.8%"),
    (9,  "TechCore Inc",    147.80, "+1.7%", "NexGen Systems",   201.30, "+0.4%"),
    (10, "CloudVault Corp", 162.10, "-0.9%", "CyberLink Corp",   184.20, "+2.2%"),
    (11, "ByteMatrix Inc",  99.80,  "+0.8%", "PixelForge Ltd",   125.30, "-0.6%"),
    (12, "SoftWave Inc",    138.40, "+1.3%", "TechCore Inc",     149.90, "+1.9%"),
    (13, "NexGen Systems",  204.70, "+0.5%", "DataStream Ltd",   91.20,  "-1.1%"),
    (14, "CyberLink Corp",  186.50, "+1.4%", "ByteMatrix Inc",   102.10, "+2.4%"),
    (15, "TechCore Inc",    152.30, "+2.6%", "PixelForge Ltd",   127.80, "+0.9%"),
]

# Stock returns (actual % as float for calculation)
STOCK_RETURNS = {
    1:  (0.014,  -0.008),
    2:  (0.023,   0.007),
    3:  (-0.005,  0.019),
    4:  (0.011,  -0.012),
    5:  (0.009,   0.028),
    6:  (0.016,  -0.003),
    7:  (0.021,   0.006),
    8:  (-0.014,  0.018),
    9:  (0.017,   0.004),
    10: (-0.009,  0.022),
    11: (0.008,  -0.006),
    12: (0.013,   0.019),
    13: (0.005,  -0.011),
    14: (0.014,   0.024),
    15: (0.026,   0.009),
}

DATA_FILE = "responses.csv"
CSV_HEADERS = [
    "participant_id", "condition", "hold_duration",
    "investment_goal", "risk_tolerance", "sector_choice",
    "prolific_id", "started_at", "completed_at",
] + [f"R{r}_{field}" for r in range(1,16) for field in ["alloc","conf","aci","return"]] + [
    "total_return", "benchmark_return", "portfolio_score", "mean_confidence",
    "mean_accuracy", "oci", "mean_aci",
    "age","gender","education","experience","robo_prior","manipulation_check","open_text"
]

def ensure_csv():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w', newline='') as f:
            csv.DictWriter(f, fieldnames=CSV_HEADERS).writeheader()

def save_response(data):
    ensure_csv()
    with open(DATA_FILE, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEADERS, extrasaction='ignore')
        w.writerow(data)

def calc_summary(allocations, confidences, round_nums):
    if not allocations:
        return {"avg_a": 500, "avg_b": 500, "avg_conf": 50.0, "avg_aci": 0.0, "style": "Balanced"}
    avg_slider = sum(allocations) / len(allocations)
    avg_a = round(avg_slider * 10)
    avg_b = 1000 - avg_a
    avg_conf = round(sum(confidences) / len(confidences), 1)
    avg_aci = round(abs(avg_slider - 50) * 2 / 100, 2)
    if avg_aci >= 0.6:
        style = "Highly concentrated investor"
    elif avg_aci >= 0.3:
        style = "Moderately concentrated investor"
    else:
        style = "Balanced diversified investor"
    return {"avg_a": avg_a, "avg_b": avg_b, "avg_conf": avg_conf, "avg_aci": avg_aci, "style": style}

def calc_final(session_data):
    total_return = 0
    benchmark_return = 0
    correct_rounds = 0
    allocations = []
    confidences = []
    acis = []
    for rnd, sa, pa, ca, sb, pb, cb in TECH_ROUNDS:
        alloc = session_data.get(f"R{rnd}_alloc", 50)
        conf = session_data.get(f"R{rnd}_conf", 50)
        ret_a, ret_b = STOCK_RETURNS[rnd]
        alloc_a = alloc * 10
        alloc_b = 1000 - alloc_a
        actual_return = (alloc_a * ret_a) + (alloc_b * ret_b)
        bench_return = (500 * ret_a) + (500 * ret_b)
        total_return += actual_return
        benchmark_return += bench_return
        aci = abs(alloc - 50) * 2 / 100
        acis.append(aci)
        allocations.append(alloc)
        confidences.append(conf)
        if actual_return >= bench_return:
            correct_rounds += 1
    mean_conf = sum(confidences) / len(confidences) if confidences else 50
    mean_acc = (correct_rounds / 15) * 100
    oci = round(mean_conf - mean_acc, 1)
    mean_aci = round(sum(acis) / len(acis), 3)
    portfolio_score = round(total_return - benchmark_return, 2)
    return {
        "total_return": round(total_return, 2),
        "benchmark_return": round(benchmark_return, 2),
        "portfolio_score": portfolio_score,
        "mean_confidence": round(mean_conf, 1),
        "mean_accuracy": round(mean_acc, 1),
        "oci": oci,
        "mean_aci": mean_aci,
        "correct_rounds": correct_rounds,
    }

# ── ROUTES ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    prolific_id = request.args.get('PROLIFIC_PID', '')
    session.clear()
    session['participant_id'] = str(uuid.uuid4())[:8]
    session['prolific_id'] = prolific_id
    session['condition'] = random.choice(['A', 'B'])
    session['started_at'] = datetime.now().isoformat()
    session['current_round'] = 1
    session['round_data'] = {}
    return render_template('prestudy.html')

@app.route('/prestudy', methods=['POST'])
def prestudy_submit():
    session['hold_duration'] = request.form.get('hold_duration', '')
    session['investment_goal'] = request.form.get('investment_goal', '')
    session['risk_tolerance'] = request.form.get('risk_tolerance', '')
    session['sector_choice'] = request.form.get('sector_choice', '')
    return redirect(url_for('round_page', rnd=1))

@app.route('/round/<int:rnd>')
def round_page(rnd):
    if rnd < 1 or rnd > 15:
        return redirect(url_for('final'))
    rnd_data = TECH_ROUNDS[rnd-1]
    condition = session.get('condition', 'A')
    return render_template('round.html',
        rnd=rnd,
        rnd_data=rnd_data,
        condition=condition,
        hold=session.get('hold_duration',''),
        goal=session.get('investment_goal',''),
        risk=session.get('risk_tolerance',''),
        total_rounds=15)

@app.route('/round/<int:rnd>/submit', methods=['POST'])
def round_submit(rnd):
    alloc = float(request.form.get('allocation', 50))
    conf = float(request.form.get('confidence', 50))
    aci = abs(alloc - 50) * 2 / 100
    ret_a, ret_b = STOCK_RETURNS[rnd]
    alloc_a = alloc * 10
    alloc_b = 1000 - alloc_a
    actual_return = (alloc_a * ret_a) + (alloc_b * ret_b)
    rd = session.get('round_data', {})
    rd[f'R{rnd}_alloc'] = alloc
    rd[f'R{rnd}_conf'] = conf
    rd[f'R{rnd}_aci'] = round(aci, 3)
    rd[f'R{rnd}_return'] = round(actual_return, 2)
    session['round_data'] = rd
    session['current_round'] = rnd + 1
    # Show trajectory page
    return redirect(url_for('trajectory', rnd=rnd))

@app.route('/trajectory/<int:rnd>')
def trajectory(rnd):
    rnd_data = TECH_ROUNDS[rnd-1]
    next_url = url_for('feedback', phase=1) if rnd == 5 else \
               url_for('feedback', phase=2) if rnd == 10 else \
               url_for('final_results') if rnd == 15 else \
               url_for('round_page', rnd=rnd+1)
    return render_template('trajectory.html', rnd=rnd, rnd_data=rnd_data, next_url=next_url)

@app.route('/feedback/<int:phase>')
def feedback(phase):
    rd = session.get('round_data', {})
    start_r = 1 if phase == 1 else 6
    end_r = 5 if phase == 1 else 10
    allocations = [rd.get(f'R{r}_alloc', 50) for r in range(start_r, end_r+1)]
    confidences = [rd.get(f'R{r}_conf', 50) for r in range(start_r, end_r+1)]
    summary = calc_summary(allocations, confidences, list(range(start_r, end_r+1)))
    next_round = 6 if phase == 1 else 11
    condition = session.get('condition', 'A')
    return render_template('feedback.html',
        phase=phase, summary=summary,
        start_r=start_r, end_r=end_r,
        next_round=next_round,
        condition=condition,
        hold=session.get('hold_duration',''),
        goal=session.get('investment_goal',''),
        risk=session.get('risk_tolerance',''))

@app.route('/final_results')
def final_results():
    rd = session.get('round_data', {})
    results = calc_final(rd)
    return render_template('final_results.html', results=results)

@app.route('/post_survey', methods=['GET', 'POST'])
def post_survey():
    if request.method == 'POST':
        rd = session.get('round_data', {})
        results = calc_final(rd)
        row = {
            'participant_id': session.get('participant_id'),
            'condition': session.get('condition'),
            'hold_duration': session.get('hold_duration'),
            'investment_goal': session.get('investment_goal'),
            'risk_tolerance': session.get('risk_tolerance'),
            'sector_choice': session.get('sector_choice'),
            'prolific_id': session.get('prolific_id'),
            'started_at': session.get('started_at'),
            'completed_at': datetime.now().isoformat(),
            **{k: v for k, v in rd.items()},
            **results,
            'age': request.form.get('age'),
            'gender': request.form.get('gender'),
            'education': request.form.get('education'),
            'experience': request.form.get('experience'),
            'robo_prior': request.form.get('robo_prior'),
            'manipulation_check': request.form.get('manipulation_check'),
            'open_text': request.form.get('open_text'),
        }
        save_response(row)
        prolific_id = session.get('prolific_id', '')
        return redirect(url_for('thankyou', pid=prolific_id))
    return render_template('post_survey.html')

@app.route('/thankyou')
def thankyou():
    pid = request.args.get('pid', '')
    return render_template('thankyou.html', pid=pid)

@app.route('/data')
def download_data():
    """Simple data view — password protect in production"""
    pw = request.args.get('pw', '')
    if pw != os.environ.get('DATA_PASSWORD', 'raj_data_2024'):
        return "Access denied", 403
    if not os.path.exists(DATA_FILE):
        return "No data yet", 404
    with open(DATA_FILE, 'r') as f:
        content = f.read()
    return content, 200, {'Content-Type': 'text/csv',
                          'Content-Disposition': 'attachment; filename=responses.csv'}

if __name__ == '__main__':
    ensure_csv()
    app.run(debug=True, port=5000)

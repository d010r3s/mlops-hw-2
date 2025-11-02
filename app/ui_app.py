from flask import Flask, render_template_string
import psycopg2
import pandas as pd
import plotly.express as px
import plotly.io as pio

app = Flask(__name__)

HTML = """
<h2>Fraud Detection Dashboard</h2>
<form method="get" action="/">
  <button type="submit">Посмотреть результаты</button>
</form>
{{ table | safe }}
{{ plot | safe }}
"""

@app.route("/")
def index():
    try:
        conn = psycopg2.connect("dbname=fraud_scores user=user password=pass host=postgres")
        df = pd.read_sql("SELECT * FROM scores ORDER BY created_at DESC LIMIT 100", conn)
        conn.close()
    except Exception as e:
        return f"<h3>Ошибка подключения к БД: {e}</h3>"

    frauds = df[df["fraud_flag"] == 1].head(10)
    table = frauds.to_html(index=False) if not frauds.empty else "<p>Нет фродовых транзакций</p>"

    if not df.empty:
        fig = px.histogram(df, x="score", nbins=20, title="Распределение скорингов")
        plot_html = pio.to_html(fig, full_html=False)
    else:
        plot_html = "<p>Нет данных для отображения графика</p>"

    return render_template_string(HTML, table=table, plot=plot_html)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

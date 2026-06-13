import datetime
import subprocess
import requests
import feedparser
from dash import Dash, html, dcc, Input, Output
from ics import Calendar

calendar_url = 'webcal://p164-caldav.icloud.com/published/2/MTUxNjAyODU4MjE1MTYwMr2AJsqbYhCPxep-ns0Hob-kcP5YxzOtbD4OOMsMQankt4ROeWH6sgYocsGZVKcvE1vb8onlumNz38Wbrt3bAKQ'

external_stylesheets = [
    "https://fonts.googleapis.com/css2?family=Cabin:wght@400;500;600;700&display=swap"
]

def get_weather():
    #Ouray, CO
    lat = 38.0228
    lon = -107.6714

    url = f"https://api.weather.gov/points/{lat},{lon}"
    
    headers = {
        "User-Agent": "personal-weather-dashboard (parfa30@gmail.com)"
    }
    
    r = requests.get(url, headers=headers)
    data = r.json()
    
    forecast_url = data["properties"]["forecast"]
    hourly_url = data["properties"]["forecastHourly"]
    
    forecast = requests.get(forecast_url, headers=headers).json()
    current_data = requests.get(hourly_url,headers=headers).json()

    this_hour = current_data['properties']['periods'][0]
    periods = forecast['properties']['periods']

    data = {}
    data['current'] = {'temp':this_hour['temperature'],'wind':this_hour['windSpeed'],
                    'precip':this_hour['probabilityOfPrecipitation']['value'],
                    'shortForecast':this_hour['shortForecast'],
                      'icon':this_hour['icon']}
    
    for i,p in enumerate(periods[:5]):
        data[f"period_{i}"] = {'name':p["name"], 'temperature':p["temperature"],'shortForecast': p["shortForecast"],
                              'icon':p["icon"]}
    
    return data

def get_upcoming_events(ics_url, days=3):
    ics_url = ics_url.replace("webcal://", "https://")
    try:
        r = requests.get(ics_url, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print(f"Calendar fetch error: {e}")
        return None

    try:
        calendars = Calendar.parse_multiple(r.text)
    except Exception as e:
        print(f"Calendar parse error: {e}")
        return None

    now = datetime.datetime.now().astimezone()
    cutoff = now + datetime.timedelta(days=days)
    today = now.date()
    cutoff_date = cutoff.date()

    events = []

    for cal in calendars:
        for e in cal.events:
            if not e.begin:
                continue
            try:
                if e.all_day:
                    event_date = e.begin.date()
                    if today <= event_date <= cutoff_date:
                        events.append({
                            "name": e.name or "No Title",
                            "start": datetime.datetime.combine(event_date, datetime.time.min).astimezone()
                        })
                else:
                    start = e.begin.datetime
                    if start.tzinfo is None:
                        start = start.replace(tzinfo=datetime.timezone.utc)
                    start = start.astimezone()
                    if now <= start <= cutoff:
                        events.append({
                            "name": e.name or "No Title",
                            "start": start
                        })
            except Exception as ex:
                print(f"Event parse error ({e.name}): {ex}")

    events.sort(key=lambda x: x["start"])
    return events
    
def render_events(events):
    if events is None:
        return html.Div("Calendar unavailable", style={"color": "#c0392b"})
    if not events:
        return html.Div("No upcoming events")

    items = []
    for e in events:
        local_time = e["start"].astimezone()
        time_str = local_time.strftime("%a %H:%M")
        items.append(
            html.Div(
                f"{time_str} — {e['name']}",
                style={"marginBottom": "5px"}
            )
        )
    return html.Div(items)

def get_headline():
    feed = feedparser.parse(
        "https://feeds.npr.org/1001/rss.xml"
    )

    if feed.entries:
        return feed.entries[0].title

    else:
        return "No headline available"


## DASH APP ##
app = Dash(__name__, external_stylesheets=external_stylesheets)

app.layout = html.Div(
    style={
        "font-family": "Cabin, sans-serif",
        "fontWeight": "700",
        "backgroundColor": "#f3efe6",
        "color": "#2a2621",
        "height": "100vh",
        "padding": "15px",
        "opacity": "0.8",
        "overflow": "hidden",
    },

    children=[
        html.Button(
            "✕",
            id="exit-btn",
            n_clicks=0,
            style={
                "position": "fixed",
                "bottom": "20px",
                "right": "20px",
                "width": "60px",
                "height": "60px",
                "fontSize": "24px",
                "backgroundColor": "#c0392b",
                "color": "white",
                "border": "none",
                "borderRadius": "50%",
                "cursor": "pointer",
                "zIndex": "1000",
                "opacity": "0.7",
            }
        ),
        html.Div(id="exit-dummy", style={"display": "none"}),
        dcc.Interval(id="update", interval=1000),
        dcc.Interval(
            id="calendar_timer",
            interval=5 * 60 * 1000,  # every 5 minutes
            n_intervals=0
        ),
        dcc.Interval(
            id="headline_timer",
            interval=15 * 60 * 1000,
            n_intervals=0
        ),

        # Clock (top, centered)
        html.H1(
            id="clock",
            style={"textAlign": "center",
                    "margin": "0 0 10px 0",
                    "color": "#1f1f1f"
            }
        ),

        # Two-column container
        html.Div(
            [
                # Weather column
                html.Div(
                    [
                        html.Div(id="weather")
                    ],
                    style={
                        "width": "50%",
                        "padding": "12px",
                        "backgroundColor": "#f7f3eb",
                        "border": "1px solid #d8d2c5",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 2px rgba(0,0,0,0.04)",
                        "display": "flex",
                        "alignItems": "center",
                        "fontSize": "20px"
                    }
                ),

                # Calendar column
                html.Div(
                    [
                        html.Div("Upcoming", style={"fontSize": "13px", "fontWeight": "600", "letterSpacing": "2px", "textTransform": "uppercase", "opacity": "0.45", "marginBottom": "6px"}),
                        html.Div(id="calendar", style={"marginBottom": "14px"}),
                        html.Div("News", style={"fontSize": "13px", "fontWeight": "600", "letterSpacing": "2px", "textTransform": "uppercase", "opacity": "0.45", "marginBottom": "6px"}),
                        html.Div(id="headline")
                    ],
                    style={
                        "width": "50%",
                        "padding": "12px",
                        "backgroundColor": "#f7f3eb",
                        "border": "1px solid #d8d2c5",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 2px rgba(0,0,0,0.04)",
                        "alignItems": "left",
                        "fontSize": "20px",
                        "display": "flex",
                        "flexDirection": "column"
                    }
                ),
            ],
            style={
                "display": "flex",
                "flexDirection": "row",
                "gap": "12px",
            }
        )
    ]
)

@app.callback(
    Output("clock", "children"),
    Input("update", "n_intervals")
)
def update_clock(n):
    w = get_weather()
    line = w['period_0']
    now = datetime.datetime.now()
    return html.Div([
        html.P(
            now.strftime('%A'),
            style={"fontSize": "26px",
                "fontWeight": "600",
                "letterSpacing": "1px",
                "margin": "0"}
        ),
        html.P(
            now.strftime('%b %d %I:%M'),
            style={"fontSize": "100px",
                "fontWeight": "700",
                "margin": "0",
                "lineHeight": "1"}
        ),
        html.Div(
            f"{line['temperature']}°F, {line['shortForecast']}",
            style={"fontSize": "22px",
                "opacity": "0.8"}
        ),
    ])

@app.callback(
    Output("weather", "children"),
    Input("update", "n_intervals")
)
def update_weather(n):
    w = get_weather()
    lines = []
    for i in [1,2,3]:
        line = w[f'period_{i}']     
        lines.append(
            html.Div([
                html.Img(src=line["icon"], style={"height": "32px", "filter": "saturate(0.7) contrast(0.9)"}),
                html.Span(f"{line['name']}: {line['temperature']}°F, {line['shortForecast']}")
            ], style={"marginBottom": "4px"})
        ) 
    return lines

@app.callback(
    Output("calendar", "children"),
    Input("calendar_timer", "n_intervals")
)
def update_calendar(n):
    events = get_upcoming_events(calendar_url, days=3)
    return render_events(events)

@app.callback(
    Output("headline", "children"),
    Input("headline_timer", "n_intervals")
)
def update_calendar(n):
    return get_headline()

@app.callback(
    Output("exit-dummy", "children"),
    Input("exit-btn", "n_clicks"),
    prevent_initial_call=True
)
def exit_chromium(n_clicks):
    subprocess.Popen(["pkill", "-f", "chromium"])
    return ""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050)

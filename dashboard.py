import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
import json
from simulate import generate_random_customer
import requests
from concurrent.futures import ThreadPoolExecutor

st.title("Drift Detection Dashboard")

API_URL = "https://mlops-drift-engine.onrender.com"
read_pred = pd.DataFrame(requests.get(f"{API_URL}/logs?limit=500").json())
read_alerts = pd.DataFrame(requests.get(f"{API_URL}/alerts?limit=500").json())

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total predictions", len(read_pred))
with col2:
    if not read_alerts.empty:
        st.metric("High Severity Features", read_alerts[read_alerts['severity'] == 'high']['feature_name'].nunique())
    else:
        st.metric("High Severity Features", 0)
with col3:
    if not read_alerts.empty:
        st.metric("Latest Alert Severity", read_alerts.iloc[0]['severity'].upper())
    else:
        st.metric("Latest Alert Severity", "N/A")

st.info("Note: Sending 50 predictions may take up to 15 seconds. Please wait.")
if st.button("Send 50 Random Predictions"):
    with st.spinner("Sending predictions..."):        
        def send_request(_):                          
            customer = generate_random_customer()     
            requests.post("https://mlops-drift-engine.onrender.com/predict", json=customer)  

        with ThreadPoolExecutor(max_workers=10) as executor:  
            executor.map(send_request, range(50)) 

    st.success("50 predictions sent!")
    st.rerun()


left, right = st.columns(2)

with left:
    st.header("Recent Predictions")
    st.dataframe(read_pred[['id','timestamp','prediction','probability']].tail(10), use_container_width=True)

with right:
    st.header("Drift Alerts")
    if not read_alerts.empty:
        st.dataframe(read_alerts[['feature_name','severity','ks_stat','timestamp']].head(20), use_container_width=True)
    else:
        st.write("No alerts yet.")

st.header("Distribution Comparison")
features=json.load(open('model/training_stats.json'))
selected=st.selectbox('Select a feature',features.keys())
mean = features[selected]['mean']
std  = features[selected]['std']

train_values=np.random.normal(mean,std,1000)
prod_values=read_pred[selected]

fig = go.Figure()
fig.update_layout(
    barmode='overlay',
    title=f'Distribution: {selected}'
    )
fig.add_trace(go.Histogram(x=train_values, name="Training", opacity=0.7))
fig.add_trace(go.Histogram(x=prod_values, name="Production", opacity=0.7))
fig.update_layout(barmode='overlay')
st.plotly_chart(fig)

st.subheader(f"Drift Over Time: {selected}")
if not read_alerts.empty:
    feature_alerts = read_alerts[read_alerts['feature_name'] == selected]
    feature_alerts = feature_alerts.copy()
    feature_alerts['time'] = pd.to_datetime(feature_alerts['timestamp']).dt.strftime('%H:%M')
    st.line_chart(feature_alerts.set_index('time')['ks_stat'])
else:
    st.write("No drift data yet.")


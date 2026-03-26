import streamlit as st
import json
import pandas as pd

# Load the control library
def load_data():
    with open('controls_library.json', 'r') as f:
        return json.load(f)

data = load_data()

st.set_page_config(page_title="Cybersecurity Control Assessment", layout="wide")
st.title("🛡️ Cybersecurity Control Assessment Tool")

# --- SIDEBAR: INTAKE FORM ---
st.sidebar.header("Step 1: Intake Form")
risk_tier = st.sidebar.selectbox("What is the Risk Tier?", ["RT1", "RT2", "RT3", "RT4"])
data_class = st.sidebar.selectbox("Data Classification", ["Internal", "Public", "Confidential", "Highly Confidential"])
data_types = st.sidebar.multiselect("What type of data is involved?", ["PII", "PHI", "Claims", "None"])
internet_facing = st.sidebar.radio("Exposed to Internet?", ["YES", "NO"])
deployment_type = st.sidebar.selectbox("Deployment Type", ["Cloud", "Infra", "AppSec", "Both"])

selected_components = st.sidebar.multiselect(
    "Select Cloud Components", 
    ["S3", "EC2", "EKS", "API", "Lambda"]
)

# --- LOGIC ENGINE ---
is_internet = True if internet_facing == "YES" else False

def filter_controls(controls, tier, components, internet, d_types):
    filtered = []
    for c in controls:
        # Check if component matches
        if c['component'] in components:
            # Check Scenario Logic
            tier_match = tier in c['scenarios']['risk_tiers']
            internet_match = internet in c['scenarios']['internet_facing']
            # Check if any selected data type matches the control requirements
            data_match = any(dt in c['scenarios']['data_types'] for dt in d_types)
            
            if tier_match and internet_match and data_match:
                filtered.append(c)
    return filtered

# --- MAIN INTERFACE ---
if selected_components:
    relevant_controls = filter_controls(data['controls'], risk_tier, selected_components, is_internet, data_types)
    
    st.subheader(f"Applicable Controls for {', '.join(selected_components)}")
    
    responses = {}
    artifacts = {}
    
    for idx, ctrl in enumerate(relevant_controls):
        with st.expander(f"{ctrl['id']}: {ctrl['control_name']} ({ctrl['component']})"):
            st.write(f"**Question:** {ctrl['question']}")
            
            # Answer selection
            res = st.radio(f"Status##{idx}", ["Select...", "YES", "NO", "NA"], key=f"res_{idx}")
            responses[ctrl['id']] = res
            
            # Artifact upload if "YES"
            if res == "YES":
                st.info(f"Required Artifact: {ctrl['required_artifacts']}")
                artifacts[ctrl['id']] = st.file_uploader(f"Upload Evidence for {ctrl['id']}", key=f"file_{idx}")
            
            # Gap Identification
            if res == "NO":
                st.error(f"⚠️ GAP IDENTIFIED: {ctrl['guidance']}")

    # --- SUMMARY REPORT ---
    if st.button("Generate Summary Review Report"):
        st.divider()
        st.header("Summary Review Report")
        
        report_data = []
        for ctrl in relevant_controls:
            status = responses.get(ctrl['id'], "Not Answered")
            gap = "YES" if status == "NO" else "NO"
            report_data.append({
                "Control ID": ctrl['id'],
                "Component": ctrl['component'],
                "Status": status,
                "Gap Identified": gap,
                "Artifact Provided": "Uploaded" if artifacts.get(ctrl['id']) else "None"
            })
        
        df = pd.DataFrame(report_data)
        st.table(df)
        
        # Simple stats
        gaps_count = len(df[df["Gap Identified"] == "YES"])
        st.metric("Total Gaps Found", gaps_count)
        
        st.download_button(
            label="Download Report as CSV",
            data=df.to_csv(index=False),
            file_name="assessment_report.csv",
            mime="text/csv"
        )
else:
    st.info("Please select cloud components in the sidebar to begin the assessment.")
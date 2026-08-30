CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(180deg, #F5F7FF 0%, #FFFFFF 100%);
}

/* Force readable text colors app-wide (overrides dark-theme defaults) */
h1, h2, h3, h4, h5, h6, p, span, label, .stMarkdown, .stCaption {
    color: #0C2451;
}

/* Hero header */
.rr-hero {
    background: linear-gradient(135deg, #0C2451 0%, #16337A 60%, #2C5CC5 100%);
    border-radius: 20px;
    padding: 42px 40px;
    margin-bottom: 28px;
    box-shadow: 0 12px 40px rgba(12, 36, 81, 0.25);
}
.rr-hero h1 {
    color: white !important;
    font-size: 34px;
    font-weight: 800;
    margin: 0 0 6px 0;
    letter-spacing: -0.5px;
}
.rr-hero p {
    color: #C9D6F5 !important;
    font-size: 15px;
    margin: 0;
}

/* Section titles */
.rr-section-title {
    color: #0C2451 !important;
    font-size: 20px;
    font-weight: 700;
    margin: 8px 0 14px 0;
}
.rr-upload-hint {
    color: #6B7A99 !important;
    font-size: 13px;
    margin: -8px 0 16px 0;
}
.upload-label {
    color: #0C2451 !important;
    font-weight: 700;
    font-size: 14px;
    margin-bottom: 6px;
}

/* Metric cards */
.rr-metric-card {
    background: white;
    border-radius: 16px;
    padding: 22px 20px;
    box-shadow: 0 4px 20px rgba(12, 36, 81, 0.06);
    border: 1px solid #EEF1FA;
    text-align: left;
    transition: transform 0.15s ease;
}
.rr-metric-card:hover { transform: translateY(-2px); }
.rr-metric-label {
    color: #6B7A99 !important;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    margin-bottom: 6px;
}
.rr-metric-value {
    color: #0C2451 !important;
    font-size: 28px;
    font-weight: 800;
}
.rr-metric-sub {
    color: #2C5CC5 !important;
    font-size: 13px;
    font-weight: 600;
    margin-top: 4px;
}

/* Tier badges */
.badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
}
.badge-tier1 { background: #E3F5E9; color: #1A8A4B; }
.badge-tier2 { background: #E8EEFF; color: #2C5CC5; }
.badge-tier3 { background: #FFF3E0; color: #B8720A; }
.badge-unresolved { background: #FDE8E8; color: #C03434; }

/* Recovery card */
.recovery-card {
    background: white;
    border-radius: 14px;
    padding: 20px 22px;
    margin-bottom: 14px;
    border-left: 4px solid #2C5CC5;
    box-shadow: 0 3px 14px rgba(12, 36, 81, 0.06);
}
.recovery-card h4 {
    margin: 0 0 4px 0;
    color: #0C2451 !important;
    font-size: 16px;
}
.recovery-card .shortfall {
    color: #C03434 !important;
    font-weight: 700;
    font-size: 14px;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: white;
    border-radius: 14px;
    padding: 10px;
    border: 1.5px dashed #C9D6F5;
}
[data-testid="stFileUploaderDropzone"] {
    background: #F8FAFF !important;
}
[data-testid="stFileUploaderDropzone"] small {
    color: #6B7A99 !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] span {
    color: #0C2451 !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #2C5CC5 0%, #0C2451 100%);
    color: white !important;
    border: none;
    border-radius: 10px;
    padding: 10px 24px;
    font-weight: 700;
    font-size: 14px;
    box-shadow: 0 4px 14px rgba(44, 92, 197, 0.3);
}
.stButton > button:hover {
    box-shadow: 0 6px 20px rgba(44, 92, 197, 0.45);
}

/* Checkbox label */
[data-testid="stCheckbox"] label p {
    color: #0C2451 !important;
}

/* Dataframe/table container */
[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

/* Tabs */
[data-testid="stTabs"] button p {
    color: #0C2451 !important;
    font-weight: 600;
}
</style>
"""
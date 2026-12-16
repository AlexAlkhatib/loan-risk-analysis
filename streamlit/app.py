import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO

# --------------------------------------------------
# 1. Configuration de la page
# --------------------------------------------------

st.set_page_config(
    page_title="Loan Risk & Customer Profiling Analysis",
    page_icon="💳",
    layout="wide"
)

st.title("💳 Loan Risk & Customer Profiling Analysis")
st.write("Tableau de bord pour analyser les prêts et les profils clients.")

# --------------------------------------------------
# 2. Importation des fichiers
# --------------------------------------------------

st.sidebar.header("📂 Importer les fichiers")

loan_file = st.sidebar.file_uploader(
    "Loan Dataset (Excel)",
    type=["xlsx"]
)

customer_file = st.sidebar.file_uploader(
    "Customer Data (CSV)",
    type=["csv"]
)

# Les deux fichiers sont obligatoires
if loan_file is None or customer_file is None:
    st.info("Veuillez importer les deux fichiers pour commencer l'analyse.")
    st.stop()

# Lecture des fichiers
try:
    loan_data = pd.read_excel(loan_file)
    customer_data = pd.read_csv(customer_file, sep=";")

except Exception as e:
    st.error(f"Erreur lors de la lecture des fichiers : {e}")
    st.stop()

# --------------------------------------------------
# 3. Vérification des colonnes
# --------------------------------------------------

required_loan_columns = [
    "customerid",
    "purpose",
    "dti",
    "delinq.2yrs",
    "revol.util",
    "fico",
    "inq.last.6mths",
    "pub.rec",
    "int.rate",
    "log.annual.inc"
]

required_customer_columns = ["id"]

missing_loan = [
    col for col in required_loan_columns
    if col not in loan_data.columns
]

missing_customer = [
    col for col in required_customer_columns
    if col not in customer_data.columns
]

if missing_loan:
    st.error(
        "Colonnes manquantes dans loandataset.xlsx : "
        + ", ".join(missing_loan)
    )
    st.stop()

if missing_customer:
    st.error(
        "Colonne manquante dans customer_data.csv : "
        + ", ".join(missing_customer)
    )
    st.stop()

# --------------------------------------------------
# 4. Fusion des deux fichiers
# --------------------------------------------------

# Fusionner les prêts et les données clients
complete_data = pd.merge(
    loan_data,
    customer_data,
    left_on="customerid",
    right_on="id"
)

# --------------------------------------------------
# 5. Nettoyage des données
# --------------------------------------------------

# Compter les valeurs manquantes avant nettoyage
missing_before = complete_data.isnull().sum().sum()

# Supprimer les lignes contenant des valeurs manquantes
complete_data = complete_data.dropna().copy()

# Compter et supprimer les doublons
duplicates_before = complete_data.duplicated().sum()
complete_data = complete_data.drop_duplicates().copy()

# Conversion des colonnes numériques
numeric_columns = [
    "dti",
    "delinq.2yrs",
    "revol.util",
    "fico",
    "inq.last.6mths",
    "pub.rec",
    "int.rate",
    "log.annual.inc"
]

for col in numeric_columns:
    complete_data[col] = pd.to_numeric(
        complete_data[col], errors="coerce"
    )

# Supprimer les lignes devenues incomplètes après conversion
complete_data = complete_data.dropna(
    subset=numeric_columns
).copy()

if complete_data.empty:
    st.error("Aucune donnée exploitable après le nettoyage.")
    st.stop()

# --------------------------------------------------
# 6. Feature Engineering : objectif des prêts
# --------------------------------------------------

# Regrouper les objectifs de prêts en catégories
def categorize_purpose(purpose):

    if purpose in ["credit_card", "debt_consolidation"]:
        return "Financial"

    elif purpose in ["educational", "small_business"]:
        return "Educational/Business"

    else:
        return "Other"


complete_data["purpose_category"] = (
    complete_data["purpose"].apply(categorize_purpose)
)

# --------------------------------------------------
# 7. Feature Engineering : évaluation du risque
# --------------------------------------------------

# Appliquer les mêmes critères que dans le notebook
def assess_risk(row):

    if (
        row["dti"] > 20
        and row["delinq.2yrs"] > 2
        and row["revol.util"] > 60
    ):
        return "High Risk"

    else:
        return "Low Risk"


complete_data["Risk Level"] = complete_data.apply(
    assess_risk,
    axis=1
)

# --------------------------------------------------
# 8. Catégorisation du score FICO
# --------------------------------------------------

def categorize_fico(fico_score):

    if 800 <= fico_score <= 850:
        return "Excellent"

    elif 740 <= fico_score < 800:
        return "Very Good"

    elif 670 <= fico_score < 740:
        return "Good"

    elif 580 <= fico_score < 670:
        return "Fair"

    else:
        return "Poor"


complete_data["FICO Category"] = (
    complete_data["fico"].apply(categorize_fico)
)

# --------------------------------------------------
# 9. Identification des demandes et dossiers élevés
# --------------------------------------------------

# Calculer les moyennes générales
average_inq = complete_data["inq.last.6mths"].mean()
average_derog = complete_data["pub.rec"].mean()

# Identifier les clients dépassant les deux moyennes
complete_data["High_Inquieries_and_Public_Records"] = (
    (complete_data["inq.last.6mths"] > average_inq)
    & (complete_data["pub.rec"] > average_derog)
)

# --------------------------------------------------
# 10. Calcul des statistiques FICO
# --------------------------------------------------

fico_mean = complete_data["fico"].mean()
fico_median = complete_data["fico"].median()

# --------------------------------------------------
# 11. Présentation générale des données
# --------------------------------------------------

st.header("📋 Data Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Nombre de prêts",
    f"{len(complete_data):,}"
)

col2.metric(
    "Valeurs manquantes supprimées",
    f"{missing_before:,}"
)

col3.metric(
    "Doublons supprimés",
    f"{duplicates_before:,}"
)

with st.expander("Afficher les premières lignes"):
    st.dataframe(
        complete_data.head(10),
        use_container_width=True
    )

with st.expander("Afficher les statistiques descriptives"):
    st.dataframe(
        complete_data.describe(),
        use_container_width=True
    )

# --------------------------------------------------
# 12. Indicateurs clés
# --------------------------------------------------

st.header("📊 Key Performance Indicators")

high_risk_count = (
    complete_data["Risk Level"] == "High Risk"
).sum()

low_risk_count = (
    complete_data["Risk Level"] == "Low Risk"
).sum()

high_inq_count = (
    complete_data["High_Inquieries_and_Public_Records"]
).sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("High Risk", f"{high_risk_count:,}")
col2.metric("Low Risk", f"{low_risk_count:,}")
col3.metric("FICO Mean", f"{fico_mean:.2f}")
col4.metric("FICO Median", f"{fico_median:.2f}")

st.metric(
    "Clients avec demandes et dossiers élevés",
    f"{high_inq_count:,}"
)

# --------------------------------------------------
# 13. Analyse des objectifs des prêts
# --------------------------------------------------

st.header("🎯 Loan Purpose Distribution")

purpose_data = (
    complete_data["purpose"]
    .value_counts()
    .reset_index()
)

purpose_data.columns = ["Purpose", "Number of Loans"]

st.bar_chart(
    purpose_data,
    x="Purpose",
    y="Number of Loans"
)

# Analyse par catégorie d'objectif
st.subheader("Loan Purpose Categories")

purpose_category_data = (
    complete_data["purpose_category"]
    .value_counts()
    .reset_index()
)

purpose_category_data.columns = [
    "Purpose Category",
    "Number of Loans"
]

st.bar_chart(
    purpose_category_data,
    x="Purpose Category",
    y="Number of Loans"
)

# --------------------------------------------------
# 14. Analyse du risque
# --------------------------------------------------

st.header("⚠️ Loan Risk Analysis")

risk_data = (
    complete_data["Risk Level"]
    .value_counts()
    .reset_index()
)

risk_data.columns = ["Risk Level", "Number of Customers"]

st.bar_chart(
    risk_data,
    x="Risk Level",
    y="Number of Customers"
)

# --------------------------------------------------
# 15. Analyse des scores FICO
# --------------------------------------------------

st.header("📈 FICO Score Analysis")

fico_category_data = (
    complete_data["FICO Category"]
    .value_counts()
    .reindex(
        ["Excellent", "Very Good", "Good", "Fair", "Poor"],
        fill_value=0
    )
    .reset_index()
)

fico_category_data.columns = [
    "FICO Category",
    "Number of Customers"
]

st.bar_chart(
    fico_category_data,
    x="FICO Category",
    y="Number of Customers"
)

# Histogramme des scores FICO
fig, ax = plt.subplots(figsize=(9, 5))

sns.histplot(
    complete_data["fico"],
    bins=30,
    kde=True,
    ax=ax
)

ax.set_title("Distribution of FICO Scores")
ax.set_xlabel("FICO Score")
ax.set_ylabel("Number of Customers")

st.pyplot(fig)
plt.close(fig)

# --------------------------------------------------
# 16. DTI Ratio vs Annual Income
# --------------------------------------------------

st.header("💰 Debt-to-Income Ratio vs Annual Income")

fig, ax = plt.subplots(figsize=(9, 5))

sns.scatterplot(
    data=complete_data,
    x="log.annual.inc",
    y="dti",
    ax=ax
)

ax.set_title("Debt-to-Income Ratio vs Annual Income")
ax.set_xlabel("Log Annual Income")
ax.set_ylabel("DTI Ratio")

st.pyplot(fig)
plt.close(fig)

# --------------------------------------------------
# 17. DTI Ratio vs FICO Score
# --------------------------------------------------

st.header("📉 Debt-to-Income Ratio vs FICO Score")

fig, ax = plt.subplots(figsize=(9, 5))

sns.scatterplot(
    data=complete_data,
    x="fico",
    y="dti",
    ax=ax
)

ax.set_title("Debt-to-Income Ratio vs FICO Score")
ax.set_xlabel("FICO Score")
ax.set_ylabel("DTI Ratio")

st.pyplot(fig)
plt.close(fig)

# --------------------------------------------------
# 18. Taux d'intérêt par niveau de risque
# --------------------------------------------------

st.header("📊 Interest Rate by Risk Level")

fig, ax = plt.subplots(figsize=(9, 5))

sns.boxplot(
    data=complete_data,
    x="Risk Level",
    y="int.rate",
    ax=ax
)

ax.set_title("Interest Rate vs Risk Category")
ax.set_xlabel("Risk Level")
ax.set_ylabel("Interest Rate")

st.pyplot(fig)
plt.close(fig)

# --------------------------------------------------
# 19. Filtrer les profils clients
# --------------------------------------------------

st.header("🔎 Customer Profile Explorer")

# Sélection du niveau de risque
risk_options = ["All"] + sorted(
    complete_data["Risk Level"].unique().tolist()
)

selected_risk = st.selectbox(
    "Sélectionner un niveau de risque",
    risk_options
)

# Sélection de la catégorie FICO
fico_options = ["All"] + [
    "Excellent", "Very Good", "Good", "Fair", "Poor"
]

selected_fico = st.selectbox(
    "Sélectionner une catégorie FICO",
    fico_options
)

filtered_data = complete_data.copy()

if selected_risk != "All":
    filtered_data = filtered_data[
        filtered_data["Risk Level"] == selected_risk
    ]

if selected_fico != "All":
    filtered_data = filtered_data[
        filtered_data["FICO Category"] == selected_fico
    ]

st.write(f"Nombre de profils trouvés : {len(filtered_data):,}")

st.dataframe(
    filtered_data,
    use_container_width=True
)

# --------------------------------------------------
# 20. Téléchargement des résultats
# --------------------------------------------------

st.header("📥 Download Analysis Results")

output = BytesIO()

with pd.ExcelWriter(output, engine="openpyxl") as writer:

    # Données complètes avec les nouvelles variables
    complete_data.to_excel(
        writer,
        sheet_name="Complete Analysis",
        index=False
    )

    # Clients à risque élevé
    complete_data[
        complete_data["Risk Level"] == "High Risk"
    ].to_excel(
        writer,
        sheet_name="High Risk",
        index=False
    )

    # Profils avec demandes et dossiers élevés
    complete_data[
        complete_data["High_Inquieries_and_Public_Records"]
    ].to_excel(
        writer,
        sheet_name="High Inquiries Records",
        index=False
    )

    # Profils filtrés dans le tableau de bord
    filtered_data.to_excel(
        writer,
        sheet_name="Filtered Profiles",
        index=False
    )

    # Statistiques des scores FICO
    fico_category_data.to_excel(
        writer,
        sheet_name="FICO Categories",
        index=False
    )

st.download_button(
    label="📥 Télécharger les résultats Excel",
    data=output.getvalue(),
    file_name="loan_risk_customer_analysis.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.success("Analyse terminée avec succès !")
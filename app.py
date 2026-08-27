import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from faker import Faker

st.set_page_config(
    page_title="Company Employee Dashboard",
    page_icon="👥",
    layout="wide",
)

SEED = 48
EMPLOYEE_COUNT = 10_000

DEPARTMENTS = {
    "Engineering": [
        ("Software Engineer I", 72000, 98000),
        ("Software Engineer II", 90000, 125000),
        ("Senior Software Engineer", 115000, 155000),
        ("Engineering Manager", 130000, 175000),
        ("Data Engineer", 90000, 135000),
    ],
    "Data & Analytics": [
        ("Data Analyst", 65000, 95000),
        ("Senior Data Analyst", 85000, 120000),
        ("Data Scientist", 95000, 145000),
        ("Analytics Manager", 120000, 160000),
    ],
    "Finance": [
        ("Financial Analyst", 65000, 95000),
        ("Senior Financial Analyst", 85000, 120000),
        ("Accountant", 60000, 90000),
        ("Finance Manager", 110000, 150000),
    ],
    "Human Resources": [
        ("HR Specialist", 58000, 85000),
        ("Recruiter", 60000, 95000),
        ("HR Business Partner", 85000, 125000),
        ("HR Manager", 105000, 145000),
    ],
    "Sales": [
        ("Sales Representative", 55000, 90000),
        ("Account Executive", 75000, 120000),
        ("Sales Operations Analyst", 70000, 105000),
        ("Sales Manager", 105000, 155000),
    ],
    "Operations": [
        ("Operations Analyst", 62000, 92000),
        ("Operations Specialist", 55000, 85000),
        ("Project Manager", 85000, 125000),
        ("Operations Manager", 100000, 140000),
    ],
    "Marketing": [
        ("Marketing Specialist", 58000, 88000),
        ("Digital Marketing Analyst", 65000, 100000),
        ("Product Marketing Manager", 100000, 145000),
        ("Marketing Manager", 105000, 145000),
    ],
    "Customer Success": [
        ("Customer Success Associate", 52000, 76000),
        ("Customer Success Manager", 75000, 115000),
        ("Support Specialist", 48000, 72000),
        ("Support Manager", 85000, 120000),
    ],
}

@st.cache_data(show_spinner=False)
def generate_employees(n=EMPLOYEE_COUNT):
    random.seed(SEED)
    np.random.seed(SEED)
    fake = Faker("en_US")
    Faker.seed(SEED)

    department_names = list(DEPARTMENTS.keys())
    today = date.today()
    rows = []

    for employee_id in range(1, n + 1):
        department = random.choice(department_names)
        position, low, high = random.choice(DEPARTMENTS[department])

        first = fake.first_name()
        last = fake.last_name()
        hire_date = today - timedelta(days=random.randint(30, 365 * 18))
        salary = int(round(random.randint(low, high) / 100.0) * 100)

        rows.append(
            {
                "Employee ID": employee_id,
                "First Name": first,
                "Last Name": last,
                "Employee Name": f"{first} {last}",
                "Department": department,
                "Position": position,
                "Salary": salary,
                "Address": fake.address().replace("\n", ", "),
                "Phone": fake.phone_number(),
                "Email": f"{first}.{last}{employee_id}@examplecompany.com".lower(),
                "Hire Date": pd.Timestamp(hire_date),
            }
        )

    df = pd.DataFrame(rows)
    df["Tenure Years"] = ((pd.Timestamp(today) - df["Hire Date"]).dt.days / 365.25).round(1)

    # Create realistic reporting relationships:
    # employees report to someone earlier in the same department when possible.
    manager_ids = []
    manager_names = []
    department_history = {d: [] for d in department_names}

    for idx, row in df.iterrows():
        pool = department_history[row["Department"]]
        if not pool:
            manager_ids.append(None)
            manager_names.append("Executive Leadership")
        else:
            # Bias toward an earlier employee, making a stable hierarchy.
            manager_idx = random.choice(pool[-min(len(pool), 60):])
            manager_ids.append(int(df.loc[manager_idx, "Employee ID"]))
            manager_names.append(df.loc[manager_idx, "Employee Name"])
        department_history[row["Department"]].append(idx)

    df["Manager ID"] = manager_ids
    df["Reports To"] = manager_names
    return df

df = generate_employees()

st.title("Company Employee Dashboard")
st.caption(
    "Interactive portfolio project using a reproducible simulated dataset of 10,000 employees."
)

with st.sidebar:
    st.header("Filters")

    search = st.text_input(
        "Search employee",
        placeholder="Name, title, email, department...",
    )

    selected_departments = st.multiselect(
        "Department",
        sorted(df["Department"].unique()),
        default=sorted(df["Department"].unique()),
    )

    min_salary = int(df["Salary"].min())
    max_salary = int(df["Salary"].max())
    salary_range = st.slider(
        "Salary range",
        min_salary,
        max_salary,
        (min_salary, max_salary),
        step=1000,
        format="$%d",
    )

    min_tenure = float(df["Tenure Years"].min())
    max_tenure = float(df["Tenure Years"].max())
    tenure_range = st.slider(
        "Tenure (years)",
        min_tenure,
        max_tenure,
        (min_tenure, max_tenure),
        step=0.5,
    )

filtered = df[
    df["Department"].isin(selected_departments)
    & df["Salary"].between(*salary_range)
    & df["Tenure Years"].between(*tenure_range)
].copy()

if search.strip():
    q = search.strip().lower()
    mask = (
        filtered["Employee Name"].str.lower().str.contains(q, regex=False)
        | filtered["Position"].str.lower().str.contains(q, regex=False)
        | filtered["Department"].str.lower().str.contains(q, regex=False)
        | filtered["Email"].str.lower().str.contains(q, regex=False)
        | filtered["Reports To"].str.lower().str.contains(q, regex=False)
    )
    filtered = filtered[mask]

total_employees = len(filtered)
avg_salary = filtered["Salary"].mean() if total_employees else 0
median_salary = filtered["Salary"].median() if total_employees else 0
avg_tenure = filtered["Tenure Years"].mean() if total_employees else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Employees", f"{total_employees:,}")
c2.metric("Average Salary", f"${avg_salary:,.0f}")
c3.metric("Median Salary", f"${median_salary:,.0f}")
c4.metric("Average Tenure", f"{avg_tenure:.1f} yrs")

tab1, tab2, tab3 = st.tabs(["Employee Directory", "Analytics", "Reporting Relationships"])

with tab1:
    st.subheader("Employee Directory")

    display_columns = [
        "Employee ID",
        "Employee Name",
        "Department",
        "Position",
        "Salary",
        "Address",
        "Tenure Years",
        "Reports To",
        "Email",
        "Phone",
        "Hire Date",
    ]

    st.dataframe(
        filtered[display_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Salary": st.column_config.NumberColumn("Salary", format="$%d"),
            "Hire Date": st.column_config.DateColumn("Hire Date"),
            "Tenure Years": st.column_config.NumberColumn("Tenure", format="%.1f years"),
        },
    )

    csv = filtered[display_columns].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered employees as CSV",
        data=csv,
        file_name="filtered_employees.csv",
        mime="text/csv",
    )

with tab2:
    st.subheader("Workforce Analytics")

    if filtered.empty:
        st.warning("No employees match the current filters.")
    else:
        dept_summary = (
            filtered.groupby("Department", as_index=False)
            .agg(
                Employees=("Employee ID", "count"),
                Average_Salary=("Salary", "mean"),
                Average_Tenure=("Tenure Years", "mean"),
            )
            .sort_values("Employees", ascending=False)
        )

        left, right = st.columns(2)

        with left:
            fig_count = px.bar(
                dept_summary,
                x="Department",
                y="Employees",
                title="Employees by Department",
            )
            fig_count.update_layout(xaxis_title="", yaxis_title="Employees")
            st.plotly_chart(fig_count, use_container_width=True)

        with right:
            fig_salary = px.bar(
                dept_summary.sort_values("Average_Salary", ascending=False),
                x="Department",
                y="Average_Salary",
                title="Average Salary by Department",
            )
            fig_salary.update_layout(xaxis_title="", yaxis_title="Average Salary ($)")
            st.plotly_chart(fig_salary, use_container_width=True)

        left2, right2 = st.columns(2)

        with left2:
            fig_hist = px.histogram(
                filtered,
                x="Salary",
                nbins=30,
                title="Salary Distribution",
            )
            fig_hist.update_layout(xaxis_title="Salary ($)", yaxis_title="Employees")
            st.plotly_chart(fig_hist, use_container_width=True)

        with right2:
            fig_tenure = px.scatter(
                filtered.sample(min(1500, len(filtered)), random_state=SEED),
                x="Tenure Years",
                y="Salary",
                color="Department",
                hover_name="Employee Name",
                title="Salary vs. Tenure",
            )
            fig_tenure.update_layout(xaxis_title="Tenure (Years)", yaxis_title="Salary ($)")
            st.plotly_chart(fig_tenure, use_container_width=True)

        st.subheader("Top 10 Salaries")
        top10 = filtered.nlargest(10, "Salary")[
            ["Employee Name", "Department", "Position", "Salary", "Tenure Years"]
        ]
        st.dataframe(
            top10,
            use_container_width=True,
            hide_index=True,
            column_config={"Salary": st.column_config.NumberColumn(format="$%d")},
        )

with tab3:
    st.subheader("Reporting Relationships")

    employee_options = filtered["Employee Name"].tolist()

    if not employee_options:
        st.info("No employee is available under the current filters.")
    else:
        selected_name = st.selectbox("Select an employee", employee_options)
        employee = filtered[filtered["Employee Name"] == selected_name].iloc[0]

        st.write(f"**Employee:** {employee['Employee Name']}")
        st.write(f"**Position:** {employee['Position']}")
        st.write(f"**Department:** {employee['Department']}")
        st.write(f"**Reports to:** {employee['Reports To']}")
        st.write(f"**Salary:** ${employee['Salary']:,.0f}")
        st.write(f"**Tenure:** {employee['Tenure Years']:.1f} years")

        direct_reports = df[df["Manager ID"] == employee["Employee ID"]][
            ["Employee ID", "Employee Name", "Position", "Department", "Salary"]
        ]

        st.markdown("#### Direct Reports")
        if direct_reports.empty:
            st.caption("This employee has no direct reports in the simulated hierarchy.")
        else:
            st.dataframe(
                direct_reports,
                use_container_width=True,
                hide_index=True,
                column_config={"Salary": st.column_config.NumberColumn(format="$%d")},
            )

st.divider()
st.caption(
    "Dataset is synthetic and generated for demonstration purposes. "
    "No real employee records are used."
)

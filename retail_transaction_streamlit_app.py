import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import seaborn as sns
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import io
import base64
import json

# Set page config
st.set_page_config(
    page_title="Retail Transaction Dashboard",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.kpi-container {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 10px;
    margin: 0.5rem 0;
}
.kpi-title {
    font-size: 0.9rem;
    color: #666;
    margin-bottom: 0.2rem;
}
.kpi-value {
    font-size: 2rem;
    font-weight: bold;
    color: #1f77b4;
}
.filter-container {
    background-color: #ffffff;
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid #e6e6e6;
    margin: 1rem 0;
}
.data-cleaning-info {
    background-color: #fff3cd;
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid #ffc107;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state for filters
if 'filters_applied' not in st.session_state:
    st.session_state.filters_applied = False

# Function to load sample data
@st.cache_data
def load_sample_data():
    try:
        df = pd.read_csv('retail_data.csv')
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df.dropna(subset=['Date'], inplace=True)
        return df
    except Exception as e:
        st.error(f"Error loading sample data: {e}")
        return None

# Function to clean data
def clean_data(df, date_col, amount_col, category_col):
    original_rows = len(df)
    
    df_cleaned = df.copy()
    
    # Convert date column
    df_cleaned[date_col] = pd.to_datetime(df_cleaned[date_col], errors='coerce')
    invalid_date_count = df_cleaned[date_col].isna().sum()
    df_cleaned = df_cleaned.dropna(subset=[date_col])
    
    # Convert amount column to numeric
    df_cleaned[amount_col] = pd.to_numeric(df_cleaned[amount_col], errors='coerce')
    invalid_amount_count = df_cleaned[amount_col].isna().sum()
    df_cleaned = df_cleaned.dropna(subset=[amount_col])
    
    # Remove duplicates
    duplicate_count = df_cleaned.duplicated().sum()
    df_cleaned = df_cleaned.drop_duplicates()
    
    # Remove empty category values if category column exists
    if category_col in df_cleaned.columns:
        empty_category_count = df_cleaned[category_col].isna().sum()
        df_cleaned = df_cleaned.dropna(subset=[category_col])
    else:
        empty_category_count = 0
    
    cleaned_rows = len(df_cleaned)
    rows_removed = original_rows - cleaned_rows
    
    return df_cleaned, {
        'original_rows': original_rows,
        'cleaned_rows': cleaned_rows,
        'rows_removed': rows_removed,
        'invalid_dates': invalid_date_count,
        'invalid_amounts': invalid_amount_count,
        'duplicates': duplicate_count,
        'empty_categories': empty_category_count
    }

# Function to create downloadable CSV
def get_csv_download_link(df, filename):
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    href = f'<a href="data:file/csv;base64,{b64}" download="{filename}">Download CSV File</a>'
    return href

# Function to create downloadable Excel
def get_excel_download_link(df, filename):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Data', index=False)
    processed_data = output.getvalue()
    b64 = base64.b64encode(processed_data).decode()
    href = f'<a href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64}" download="{filename}">Download Excel File</a>'
    return href

# Sidebar - File Upload and Column Selection
st.sidebar.markdown("## 📁 Data Upload")
uploaded_file = st.sidebar.file_uploader("Upload your CSV file", type="csv")

# Load data
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        st.sidebar.success(f"✅ File uploaded successfully! {len(df):,} rows loaded.")
    except Exception as e:
        st.sidebar.error(f"❌ Error loading file: {e}")
        df = load_sample_data()
        st.sidebar.info("Using sample data instead.")
else:
    df = load_sample_data()
    st.sidebar.info("📊 Using sample data. Upload your CSV to use custom data.")

if df is not None:
    # Sidebar - Column Selection
    st.sidebar.markdown("## 📋 Column Mapping")
    
    # Get available columns
    available_columns = df.columns.tolist()
    
    # Select date column
    date_col = st.sidebar.selectbox(
        "📅 Date Column",
        options=available_columns,
        index=available_columns.index('Date') if 'Date' in available_columns else 0
    )
    
    # Select amount column
    amount_col = st.sidebar.selectbox(
        "💰 Amount Column",
        options=available_columns,
        index=available_columns.index('Amount') if 'Amount' in available_columns else 0
    )
    
    # Select category column
    category_col = st.sidebar.selectbox(
        "📦 Category Column",
        options=available_columns,
        index=available_columns.index('Product_Category') if 'Product_Category' in available_columns else 0
    )
    
    # Clean data
    df_cleaned, cleaning_stats = clean_data(df, date_col, amount_col, category_col)
    
    # Main dashboard
    st.markdown('<h1 class="main-header">🛒 Retail Transaction Dashboard</h1>', unsafe_allow_html=True)
    
    # Display data cleaning info
    st.markdown("## 🧹 Data Cleaning Summary")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Original Rows", f"{cleaning_stats['original_rows']:,}")
    with col2:
        st.metric("Cleaned Rows", f"{cleaning_stats['cleaned_rows']:,}")
    with col3:
        st.metric("Rows Removed", f"{cleaning_stats['rows_removed']:,}", 
                  delta=f"-{cleaning_stats['rows_removed']:,}")
    with col4:
        percentage = (cleaning_stats['rows_removed'] / cleaning_stats['original_rows'] * 100) if cleaning_stats['original_rows'] > 0 else 0
        st.metric("Removal Percentage", f"{percentage:.1f}%")
    
    with st.expander("📊 Detailed Cleaning Statistics"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.write(f"**Invalid Dates:** {cleaning_stats['invalid_dates']:,}")
        with col2:
            st.write(f"**Invalid Amounts:** {cleaning_stats['invalid_amounts']:,}")
        with col3:
            st.write(f"**Duplicates:** {cleaning_stats['duplicates']:,}")
        with col4:
            st.write(f"**Empty Categories:** {cleaning_stats['empty_categories']:,}")
    
    if df_cleaned.empty:
        st.error("⚠️ No valid data remaining after cleaning. Please check your CSV file for valid dates and amounts.")
        st.stop()
    
    # Sidebar filters
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 🎛️ Filters")
    
    # Date range filter
    date_range = st.sidebar.date_input(
        "📅 Select Date Range",
        value=(df_cleaned[date_col].min(), df_cleaned[date_col].max()),
        min_value=df_cleaned[date_col].min(),
        max_value=df_cleaned[date_col].max()
    )
    
    # Amount range slider
    try:
        amount_min = float(df_cleaned[amount_col].min())
        amount_max = float(df_cleaned[amount_col].max())
        amount_range = st.sidebar.slider(
            "💰 Amount Range",
            min_value=amount_min,
            max_value=amount_max,
            value=(amount_min, amount_max),
            step=10.0
        )
    except:
        amount_range = (0, 1000)
    
    # Reset filters button
    if st.sidebar.button("🔄 Reset All Filters"):
        st.rerun()
    
    # Apply filters button
    apply_filters = st.sidebar.button("✅ Apply Filters")
    
    # Filter data
    filtered_df = df_cleaned.copy()
    
    if apply_filters or st.session_state.filters_applied:
        st.session_state.filters_applied = True
        
        filtered_df = filtered_df[
            (filtered_df[date_col] >= pd.to_datetime(date_range[0])) & 
            (filtered_df[date_col] <= pd.to_datetime(date_range[1]))
        ]
        
        filtered_df = filtered_df[
            (filtered_df[amount_col] >= amount_range[0]) & 
            (filtered_df[amount_col] <= amount_range[1])
        ]
    
    # Display filter status
    if st.session_state.filters_applied:
        if len(filtered_df) == 0:
            st.error("⚠️ No matching records found with the selected filters. Please adjust your filters and try again.")
            st.stop()
        st.success(f"✅ Filters applied! Showing {len(filtered_df):,} out of {len(df_cleaned):,} cleaned records")
    else:
        st.info("ℹ️ Showing all cleaned records. Use filters in the sidebar to narrow down the data.")
    
    # KPIs Section
    st.markdown("## 📊 Key Performance Indicators")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(
            f"""
            <div class="kpi-container">
                <div class="kpi-title">Total Transactions</div>
                <div class="kpi-value">{len(filtered_df):,}</div>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    with col2:
        total_revenue = filtered_df[amount_col].sum()
        st.markdown(
            f"""
            <div class="kpi-container">
                <div class="kpi-title">Total Revenue</div>
                <div class="kpi-value">${total_revenue:.2f}</div>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    with col3:
        avg_order_value = filtered_df[amount_col].mean()
        st.markdown(
            f"""
            <div class="kpi-container">
                <div class="kpi-title">Avg Order Value</div>
                <div class="kpi-value">${avg_order_value:.2f}</div>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    # Data Summary Section
    st.markdown("## 📈 Data Summary")
    
    tab1, tab2, tab3 = st.tabs(["📊 Overview", "📋 Detailed Stats", "🔍 Data Quality"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"Revenue by {category_col}")
            try:
                category_revenue = filtered_df.groupby(category_col)[amount_col].sum().sort_values(ascending=False)
                fig_category = px.bar(
                    x=category_revenue.index, 
                    y=category_revenue.values,
                    labels={'x': category_col, 'y': 'Revenue ($)'},
                    title=f"Revenue by {category_col}"
                )
                st.plotly_chart(fig_category, use_container_width=True)
            except Exception as e:
                st.warning(f"Could not generate category chart: {e}")
        
        with col2:
            st.subheader(f"Distribution by {category_col}")
            try:
                category_counts = filtered_df[category_col].value_counts()
                fig_segment = px.pie(
                    values=category_counts.values, 
                    names=category_counts.index,
                    title=f"Distribution by {category_col}"
                )
                st.plotly_chart(fig_segment, use_container_width=True)
            except Exception as e:
                st.warning(f"Could not generate pie chart: {e}")
    
    with tab2:
        st.subheader("Detailed Statistics")
        
        # Select numeric columns
        numeric_cols = filtered_df.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_cols:
            stats_df = filtered_df[numeric_cols].describe()
            st.dataframe(stats_df, use_container_width=True)
        else:
            st.info("No numeric columns available for statistics.")
    
    with tab3:
        st.subheader("Data Quality Report")
        
        missing_data = filtered_df.isnull().sum()
        missing_percentage = (missing_data / len(filtered_df)) * 100
        
        quality_df = pd.DataFrame({
            'Column': missing_data.index,
            'Missing Count': missing_data.values,
            'Missing %': missing_percentage.values
        })
        quality_df = quality_df[quality_df['Missing Count'] > 0].sort_values('Missing Count', ascending=False)
        
        if not quality_df.empty:
            st.dataframe(quality_df, use_container_width=True)
        else:
            st.success("✅ No missing values found in the filtered dataset!")
        
        st.subheader("Data Types")
        dtype_df = pd.DataFrame({
            'Column': filtered_df.dtypes.index,
            'Data Type': filtered_df.dtypes.values
        })
        st.dataframe(dtype_df, use_container_width=True)
    
    # Visualizations Section
    st.markdown("## 📊 Interactive Visualizations")
    
    st.subheader("📈 Sales Trends Over Time")
    try:
        daily_sales = filtered_df.groupby(date_col)[amount_col].sum().reset_index()
        fig_timeseries = px.line(
            daily_sales, 
            x=date_col, 
            y=amount_col,
            title="Daily Sales Trend",
            labels={amount_col: 'Sales Amount ($)', date_col: 'Date'}
        )
        st.plotly_chart(fig_timeseries, use_container_width=True)
    except Exception as e:
        st.warning(f"Could not generate time series chart: {e}")
    
    # Export Section
    st.markdown("## 💾 Export Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📥 Export Filtered Data (CSV)"):
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"filtered_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    with col2:
        if st.button("📥 Export Summary Stats (CSV)"):
            summary_stats = filtered_df.describe()
            csv = summary_stats.to_csv()
            st.download_button(
                label="Download Summary Stats",
                data=csv,
                file_name=f"summary_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    # Raw Data Section
    st.markdown("## 🔍 Raw Data Viewer")
    
    show_sample = st.checkbox("Show Sample Data (first 1000 rows)")
    if show_sample:
        st.dataframe(filtered_df.head(1000), use_container_width=True)
    
    with st.expander("ℹ️ Dataset Information"):
        st.write(f"**Dataset Shape:** {filtered_df.shape}")
        st.write(f"**Memory Usage:** {filtered_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
        st.write(f"**Date Range:** {filtered_df[date_col].min()} to {filtered_df[date_col].max()}")
        
    # Footer
    st.markdown("---")
    st.markdown("### 🚀 Dashboard Features")
    st.markdown("""
    - **File Upload**: Upload your own CSV or use sample data
    - **Column Mapping**: Select which columns to use for date, amount, and category
    - **Data Cleaning**: Automatically handles invalid dates, invalid amounts, duplicates, and missing values
    - **Interactive Filters**: Use sidebar widgets to filter data dynamically
    - **Real-time KPIs**: Key metrics update automatically with filters
    - **Multiple Visualizations**: Charts, graphs, and statistical summaries
    - **Export Capabilities**: Download filtered data in multiple formats
    """)
else:
    st.error("Failed to load data. Please check your file or try again.")


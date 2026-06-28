import pandas as pd 
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns 
from sqlalchemy import create_engine, text
import os 
from dotenv import load_dotenv
#streamlit page configuration
st.set_page_config(
    page_title="Chinook Sales Dashboard",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)
st.title("🎵 Chinook Sales Dashboard")
st.markdown(
    """
    Analyze sales performance by **artist**, **country**, and **time period**.
    Use the filters in the sidebar to explore the data.
    """
)

st.divider()
load_dotenv(override=True)

# db_url ="postgresql://postgres.votlqmaerezrgmqrivou:MariSang0280@aws-1-ap-southeast-2.pooler.supabase.com:6543/postgres"
# print(db_url)

db_url=f"postgresql://{os.getenv('DB_USERNAME')}:{os.getenv('PASSWORD')}@{os.getenv('HOST')}:{os.getenv('PORT')}/{os.getenv('DB_NAME')}"
# print(db_url)
engine = create_engine(db_url)
    

# USERNAME =print(os.getenv('USERNAME'))
# PASSWORD =print(os.getenv('PASSWORD'))
# HOST =print(os.getenv('HOST'))
# PORT =print(os.getenv('PORT'))
# DB_NAME =print(os.getenv('DB_NAME'))

@st.cache_data 
def load_data():
    query ="""
        SELECT
            ar.name AS artist_name,
            i.billing_country as country,
            i.invoice_date as date,
            date_part('year', invoice_date) as year,
            date_part('month', invoice_date) as month,
            i.invoice_id as invoice_id,
            i.customer_id as customer_id,
            ROUND(SUM(il.unit_price * il.quantity), 2) AS revenue
        FROM invoice_line il
        JOIN track t
            ON il.track_id = t.track_id
        JOIN album al
            ON t.album_id = al.album_id
        JOIN artist ar
            ON al.artist_id = ar.artist_id
        join invoice i
            on i.invoice_id = il.invoice_id
            GROUP BY i.customer_id, i.invoice_id, ar.name, i.billing_country, i.invoice_date
            ORDER BY revenue DESC;
    """
    with engine.connect() as conn:
        DF =pd.read_sql(text(query),conn)
    return DF
df =load_data()

df["date"] =pd.to_datetime(df["date"]).dt.floor("D")
# print(df["date"].dtypes)
# print(df.columns.tolist())
# #top ten artist by revenue 
# filter_df =df
# highest_revenue = filter_df.groupby(["artist_name"])["revenue"].sum().reset_index().sort_values(by="revenue", ascending=False).head(10)
# print(filter_df.info())

#creating filters 
st.sidebar.title("Chinook Dasboard Filters")
filter_df =df.copy()
#artist filter
select_artist =st.sidebar.multiselect( 
    "select your artist",
    options =df["artist_name"].unique(),
    default =df["artist_name"].unique())
filter_df =filter_df[ 
    (filter_df["artist_name"].notna())
    &(filter_df["artist_name"].isin(select_artist))]

#CREATING country FILTER
select_country =st.sidebar.multiselect("Select your country",
                                       options =df["country"].unique(),
                                       default =df["country"].unique()
                                       )
filter_df =filter_df[(filter_df["country"].notna()) & (filter_df["country"].isin(select_country))]

#creating date filter 
start_date =filter_df["date"].min()
end_date =filter_df["date"].max()
select_date_range =st.sidebar.date_input("select your require date",
                                          value=(start_date, end_date))
start_date, end_date =select_date_range

filter_df =filter_df[ 
    (filter_df["date"] >= pd.Timestamp(start_date))
    & (filter_df["date"] <= pd.Timestamp(end_date))]

#creating key perfromer index
st.header("business performer index")
col1, col2, col3 =st.columns(3)
col1.metric( 
    "total revenue:",
    f"${filter_df['revenue'].sum():,.2f}")
col2.metric( 
    "total invoice:",
    f"{filter_df['invoice_id'].nunique()}")
col3.metric( 
    "total customer:",
    f"{filter_df['customer_id'].nunique()}")

#top ten artist by revenue 
st.subheader("top ten artist by revenue")
highest_revenue = filter_df.groupby(["artist_name"])["revenue"].sum().reset_index().sort_values(by="revenue", ascending=False).head(10)

#displayng the highest earning artists in bar graph
fig, ax =plt.subplots()
sns.barplot( 
    data =highest_revenue,
    x ="artist_name",
    y ="revenue",
    ax =ax
)
ax.set_title("top ten artist  by revenue")
st.pyplot(fig)

#monthly sales 
st.subheader("monthly sales")
monthly_sales =filter_df.groupby(["year", "month"])["revenue"].sum().reset_index().sort_values(by =["year", "month"], ascending =False).head(20)
monthly_sales["date"] =pd.to_datetime( 
    monthly_sales[["year", "month"]].assign(day=1))

#displaying monthly sales in line chart
fig1, ax1 =plt.subplots()
sns.lineplot( 

    data =monthly_sales,
    x ="date",
    y ="revenue",
    markers="o",
    ax =ax1)
ax1.set_title("monthly sales of latest 20 months")
ax1.tick_params(axis="x", rotation=45)
st.pyplot(fig1)

#revenue by country
st.subheader("revenue trend over country")
revenue_by_country =filter_df.groupby("country")["revenue"].sum().reset_index().sort_values(by=["revenue"], ascending=False)

#displaying in chart
fig2, ax2 =plt.subplots()
sns.barplot( 
    data =revenue_by_country,
    x ="revenue",
    y ="country",
    ax =ax2)
ax2.set_title("revenue by country ")
st.pyplot(fig2)

st.divider()
#displaying raw data table 
with st.expander("view raw data"):
    st.dataframe(
        filter_df,
        column_config={
            "date": st.column_config.DateColumn(
                "Invoice Date",
                format="YYYY-MM-DD"
            )
        }
    )

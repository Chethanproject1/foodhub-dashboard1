"""FoodHub Orders Dashboard - Streamlit app."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="FoodHub Orders Dashboard", page_icon="🍔", layout="wide")

DATA_PATH = Path(__file__).parent / "foodhub_order.csv"


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["rating_num"] = pd.to_numeric(df["rating"].replace("Not given", pd.NA), errors="coerce")
    df["total_time"] = df["food_preparation_time"] + df["delivery_time"]
    df["cost_bucket"] = pd.cut(
        df["cost_of_the_order"],
        bins=[0, 10, 20, 30, 40],
        labels=["< $10", "$10–20", "$20–30", "$30+"],
    )
    return df


df_all = load_data(DATA_PATH)

# ---------------- Sidebar filters ----------------
with st.sidebar:
    st.header("Filters")
    days = st.multiselect(
        "Day of the week",
        sorted(df_all["day_of_the_week"].unique()),
        default=sorted(df_all["day_of_the_week"].unique()),
    )
    cuisines = st.multiselect(
        "Cuisine type",
        sorted(df_all["cuisine_type"].unique()),
        default=sorted(df_all["cuisine_type"].unique()),
    )
    cmin, cmax = float(df_all["cost_of_the_order"].min()), float(df_all["cost_of_the_order"].max())
    cost_range = st.slider("Order cost ($)", cmin, cmax, (cmin, cmax))
    rating_opts = ["Not given", "3", "4", "5"]
    ratings = st.multiselect("Rating", rating_opts, default=rating_opts)

df = df_all[
    df_all["day_of_the_week"].isin(days)
    & df_all["cuisine_type"].isin(cuisines)
    & df_all["cost_of_the_order"].between(*cost_range)
    & df_all["rating"].astype(str).isin(ratings)
]

st.title("🍔 FoodHub Orders Dashboard")
st.caption(f"Showing {len(df):,} of {len(df_all):,} orders")

if df.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

# ---------------- KPIs ----------------
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Orders", f"{len(df):,}", border=True)
k2.metric("Revenue", f"${df['cost_of_the_order'].sum():,.0f}", border=True)
k3.metric("Avg order", f"${df['cost_of_the_order'].mean():.2f}", border=True)
avg_rating = df["rating_num"].mean()
k4.metric("Avg rating", "—" if pd.isna(avg_rating) else f"{avg_rating:.2f} ⭐", border=True)
k5.metric("Avg prep time", f"{df['food_preparation_time'].mean():.1f} min", border=True)
k6.metric("Avg delivery", f"{df['delivery_time'].mean():.1f} min", border=True)

tab_overview, tab_rest, tab_time, tab_data = st.tabs(
    ["📊 Overview", "🏪 Restaurants", "⏱️ Time analysis", "📄 Data"]
)

# ---------------- Overview ----------------
with tab_overview:
    c1, c2 = st.columns(2)
    with c1:
        cu = df["cuisine_type"].value_counts().reset_index()
        cu.columns = ["cuisine_type", "orders"]
        fig = px.bar(cu, x="orders", y="cuisine_type", orientation="h",
                     title="Orders by cuisine", color="orders", color_continuous_scale="Oranges")
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
        st.plotly_chart(fig, alt="Number of orders per cuisine type")
    with c2:
        rev = df.groupby("cuisine_type", as_index=False)["cost_of_the_order"].sum()
        fig = px.pie(rev, names="cuisine_type", values="cost_of_the_order",
                     title="Revenue share by cuisine", hole=0.45)
        st.plotly_chart(fig, alt="Share of total revenue by cuisine")

    c3, c4 = st.columns(2)
    with c3:
        fig = px.histogram(df, x="cost_of_the_order", nbins=30, color="day_of_the_week",
                           title="Order cost distribution", barmode="overlay", opacity=0.7)
        st.plotly_chart(fig, alt="How order costs are distributed, weekday vs weekend")
    with c4:
        rc = df["rating"].astype(str).value_counts().reindex(rating_opts).fillna(0).reset_index()
        rc.columns = ["rating", "orders"]
        fig = px.bar(rc, x="rating", y="orders", title="Rating distribution",
                     color="rating", text="orders")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, alt="How many orders received each rating")

    c5, c6 = st.columns(2)
    with c5:
        dw = df["day_of_the_week"].value_counts().reset_index()
        dw.columns = ["day_of_the_week", "orders"]
        fig = px.pie(dw, names="day_of_the_week", values="orders", title="Weekday vs weekend orders")
        st.plotly_chart(fig, alt="Split of orders between weekdays and weekends")
    with c6:
        cr = df.dropna(subset=["rating_num"]).groupby("cuisine_type", as_index=False)["rating_num"].mean()
        fig = px.bar(cr.sort_values("rating_num"), x="rating_num", y="cuisine_type",
                     orientation="h", title="Avg rating by cuisine (rated orders)",
                     range_x=[3, 5], color="rating_num", color_continuous_scale="Greens")
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig, alt="Average customer rating for each cuisine")

# ---------------- Restaurants ----------------
with tab_rest:
    top_n = st.slider("Top N restaurants", 5, 25, 10)
    rest = (
        df.groupby("restaurant_name")
        .agg(orders=("order_id", "count"),
             revenue=("cost_of_the_order", "sum"),
             avg_rating=("rating_num", "mean"),
             rating_count=("rating_num", "count"))
        .reset_index()
    )
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(rest.nlargest(top_n, "orders"), x="orders", y="restaurant_name",
                     orientation="h", title=f"Top {top_n} restaurants by orders")
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, alt="Restaurants receiving the most orders")
    with c2:
        fig = px.bar(rest.nlargest(top_n, "revenue"), x="revenue", y="restaurant_name",
                     orientation="h", title=f"Top {top_n} restaurants by revenue",
                     color_discrete_sequence=["#2ca02c"])
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, alt="Restaurants generating the most revenue")

    st.subheader("Promotional offer candidates")
    st.caption("Restaurants with more than 50 ratings and an average rating above 4")
    promo = rest[(rest["rating_count"] > 50) & (rest["avg_rating"] > 4)].sort_values(
        "avg_rating", ascending=False)
    st.dataframe(promo, hide_index=True, alt="Highly rated restaurants eligible for promotion",
                 column_config={"revenue": st.column_config.NumberColumn(format="$%.2f"),
                                "avg_rating": st.column_config.NumberColumn(format="%.2f")})

# ---------------- Time analysis ----------------
with tab_time:
    c1, c2 = st.columns(2)
    with c1:
        fig = px.box(df, x="day_of_the_week", y="delivery_time", color="day_of_the_week",
                     title="Delivery time: weekday vs weekend")
        st.plotly_chart(fig, alt="Delivery times are compared between weekdays and weekends")
    with c2:
        fig = px.box(df, x="cuisine_type", y="food_preparation_time",
                     title="Food preparation time by cuisine")
        st.plotly_chart(fig, alt="Food preparation time spread per cuisine")

    c3, c4 = st.columns(2)
    with c3:
        fig = px.histogram(df, x="total_time", nbins=25,
                           title="Total time (prep + delivery) distribution")
        fig.add_vline(x=60, line_dash="dash", line_color="red", annotation_text="60 min")
        st.plotly_chart(fig, alt="Total order-to-delivery time distribution with 60-minute mark")
        pct = (df["total_time"] > 60).mean() * 100
        st.info(f"**{pct:.1f}%** of orders take more than 60 minutes from order to delivery.")
    with c4:
        fig = px.scatter(df, x="cost_of_the_order", y="total_time", color="cuisine_type",
                         title="Order cost vs total time", opacity=0.6)
        st.plotly_chart(fig, alt="Relationship between order cost and total time")

# ---------------- Data ----------------
with tab_data:
    st.dataframe(df.drop(columns=["rating_num", "cost_bucket"]), hide_index=True,
                 alt="Filtered FoodHub order records")
    st.download_button("Download filtered data (CSV)",
                       df.drop(columns=["rating_num", "cost_bucket"]).to_csv(index=False),
                       file_name="foodhub_filtered.csv", mime="text/csv")

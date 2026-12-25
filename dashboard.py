"""Merchandising dashboard. Run from this folder:  python -m streamlit run dashboard.py

Decision it supports: which class and which items should we fix first, and why?
"""
import pandas as pd
import plotly.express as px
import streamlit as st

BLUE, RED, GREY = "#257de0", "#dc3c3d", "#c9c9c9"
AGE_LABELS = ["18-29", "30-39", "40-49", "50-59", "60+"]

# Rough word lists. Part C replaces these with labels from the language model.
TOPIC_WORDS = {
    "Fit or size": r"\b(?:fit|fits|size|sizing|small|large|tight|loose|huge|short|boxy)\b",
    "Fabric": r"\b(?:fabric|material|itchy|thin|sheer|scratchy|see through)\b",
    "Quality": r"\b(?:quality|cheap|cheaply|hole|holes|ripped|seam|seams|pilling)\b",
    "Style or colour": r"\b(?:style|color|colors|design|pattern|unflattering|flattering)\b",
    "Price": r"\b(?:price|priced|expensive|money|worth)\b",
}


@st.cache_data  # read the file once, then remember it
def load_data():
    df = pd.read_csv("Womens Clothing E-Commerce Reviews.csv", index_col=0)
    df.columns = ["clothing_id", "age", "title", "text", "rating", "recommended",
                  "votes", "division", "department", "class_name"]
    df = df.dropna(subset=["department"])
    df["age_group"] = pd.cut(df["age"], [17, 29, 39, 49, 59, 120], labels=AGE_LABELS)
    df["not_recommended"] = 1 - df["recommended"]
    return df


def tidy(fig, x_title, y_title=""):
    """Give every chart the same clean look."""
    fig.update_layout(height=340, margin=dict(l=0, r=10, t=10, b=0), showlegend=False,
                      xaxis_title=x_title, yaxis_title=y_title)
    return fig


st.set_page_config(page_title="Review dashboard", layout="wide")
st.title("What should we fix first?")
st.caption("Pick a department, then click a class bar. Every other view updates. Double-click the empty chart area to clear it.")

df = load_data()

# ---------- Filters ----------
left, right = st.columns([2, 1])
department = left.selectbox("Department", ["All"] + sorted(df["department"].unique()))
min_reviews = right.slider("Hide classes and items with fewer reviews than", 10, 200, 30, step=10)
data = df if department == "All" else df[df["department"] == department]

# ---------- View 1: classes (click to filter everything below) ----------
classes = data.groupby("class_name").agg(
    reviews=("rating", "size"), unhappy=("not_recommended", "sum"), rate=("not_recommended", "mean")).reset_index()
classes = classes[classes["reviews"] >= min_reviews].sort_values("rate")
classes["rate"] *= 100

if classes.empty:
    st.info("No class has enough reviews. Lower the minimum above.")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    worst = classes.iloc[-1]
    st.subheader(f"1. Most unhappy class: {worst['class_name']} ({worst['rate']:.0f}% don't recommend)")
    fig = px.bar(classes, x="rate", y="class_name", orientation="h",
                 hover_data={"rate": ":.1f", "reviews": True, "unhappy": True},
                 labels={"rate": "Not recommended (%)", "class_name": "Class",
                         "reviews": "Reviews", "unhappy": "Not recommended"})
    fig.update_traces(marker_color=RED)
    fig.update_yaxes(dtick=1)  # show every class name
    event = st.plotly_chart(tidy(fig, "Reviews that do not recommend (%)"), on_select="rerun",
                            selection_mode="points", key=f"classes_{department}_{min_reviews}")

points = event.selection.points
chosen_class = points[0]["y"] if points else None
if chosen_class:
    data = data[data["class_name"] == chosen_class]
showing = chosen_class or ("all departments" if department == "All" else department)
unhappy = data[data["recommended"] == 0]

# ---------- View 2: reasons ----------
with col2:
    texts = unhappy["text"].dropna().str.lower()
    if len(texts):
        topics = pd.Series({name: texts.str.contains(words).mean() * 100 for name, words in TOPIC_WORDS.items()})
        st.subheader(f"2. Unhappy reviews mention {topics.idxmax().lower()} most ({topics.max():.0f}%)")
        fig = px.bar(topics.sort_values(), orientation="h", labels={"value": "Unhappy reviews (%)", "index": "Topic"})
        fig.update_traces(marker_color=BLUE, hovertemplate="%{y}: %{x:.0f}%<extra></extra>")
        st.plotly_chart(tidy(fig, "Unhappy reviews that mention it (%)"), key="topics")
        st.caption("Counts words, not opinions: a review can mention fit and still like the fit.")
    else:
        st.info("No unhappy reviews with text here.")

# ---------- Headline numbers ----------
st.markdown(f"#### Now showing: {showing}")
a, b, c = st.columns(3)
a.metric("Reviews", f"{len(data):,}")
b.metric("Average rating", f"{data['rating'].mean():.2f}")
c.metric("Not recommended", f"{data['not_recommended'].mean():.1%}", help=f"{len(unhappy):,} reviews")

# ---------- Views 3 and 4 ----------
col3, col4 = st.columns(2)
with col3:
    stars = data["rating"].value_counts(normalize=True).reindex([1, 2, 3, 4, 5], fill_value=0) * 100
    st.subheader(f"3. {stars[5]:.0f}% give 5 stars, {stars[1] + stars[2]:.0f}% give only 1 or 2")
    fig = px.bar(x=stars.index.astype(str), y=stars.values, labels={"x": "Stars", "y": "Reviews (%)"})
    fig.update_traces(marker_color=[RED, RED, GREY, BLUE, BLUE], hovertemplate="%{x} stars: %{y:.1f}%<extra></extra>")
    st.plotly_chart(tidy(fig, "Stars", "Reviews (%)"), key="stars")
with col4:
    ages = data.groupby("age_group", observed=False)["not_recommended"].agg(["mean", "size"])
    ages["mean"] = (ages["mean"] * 100).where(ages["size"] >= min_reviews)  # hide small groups
    if ages["mean"].notna().any():
        st.subheader(f"4. Shoppers aged {ages['mean'].idxmax()} are least happy: {ages['mean'].max():.0f}% don't recommend")
    fig = px.bar(ages.reset_index(), x="age_group", y="mean", hover_data={"mean": ":.1f", "size": True},
                 labels={"age_group": "Age group", "mean": "Not recommended (%)", "size": "Reviews"})
    fig.update_traces(marker_color=RED)
    st.plotly_chart(tidy(fig, "Age group", "Not recommended (%)"), key="ages")
    if ages["mean"].isna().any():
        st.caption(f"Age groups with fewer than {min_reviews} reviews are hidden.")

# ---------- View 5: items, and the reviews behind them ----------
items = data.groupby(["clothing_id", "class_name"]).agg(
    unhappy=("not_recommended", "sum"), reviews=("rating", "size"), rate=("not_recommended", "mean"),
    average_rating=("rating", "mean")).reset_index()
items = items[items["reviews"] >= min_reviews].sort_values("unhappy", ascending=False).head(15).reset_index(drop=True)
items["rate"] *= 100
if items.empty:
    st.info("No item has enough reviews. Lower the minimum above.")
    st.stop()
st.subheader(f"5. Check item {items.loc[0, 'clothing_id']} first: {items.loc[0, 'unhappy']} unhappy reviews")
st.caption("Sorted by number of unhappy reviews. Tick a row to read the reviews behind it.")

picked = st.dataframe(
    items, hide_index=True, on_select="rerun", selection_mode="single-row",
    key=f"items_{showing}_{min_reviews}",
    column_config={
        "clothing_id": st.column_config.NumberColumn("Clothing ID", format="%d"),
        "class_name": "Class", "unhappy": "Not recommended", "reviews": "Reviews",
        "rate": st.column_config.NumberColumn("Not recommended %", format="%.1f"),
        "average_rating": st.column_config.NumberColumn("Average rating", format="%.2f"),
    })
row = items.iloc[picked.selection.rows[0]] if picked.selection.rows else items.iloc[0]

st.markdown(f"**Item {row['clothing_id']} ({row['class_name']}): the 5 unhappy reviews other shoppers found most helpful**")
reviews = unhappy[(unhappy["clothing_id"] == row["clothing_id"]) & (unhappy["class_name"] == row["class_name"])]
for _, r in reviews.dropna(subset=["text"]).nlargest(5, "votes").iterrows():
    st.markdown(f"- **Rating {r['rating']}, {r['votes']} helpful votes.** {r['text'].replace('$', chr(92) + '$')}")

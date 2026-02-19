import requests
import streamlit as st

# =============================
# CONFIG
# =============================
# 👉 Local run
API_BASE = "http://127.0.0.1:8000"

# 👉 After deploy (use later)
# API_BASE = "https://movie-rec-466x.onrender.com"

TMDB_IMG = "https://image.tmdb.org/t/p/w500"

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")


# =============================
# STYLES
# =============================
st.markdown(
    """
<style>
.block-container {
    padding-top: 1rem;
    max-width: 1400px;
}
.movie-title {
    font-size: 0.9rem;
    height: 2.4rem;
    overflow: hidden;
}
.card {
    border: 1px solid rgba(0,0,0,0.08);
    border-radius: 14px;
    padding: 12px;
    background: white;
}
.small {
    color: gray;
    font-size: 14px;
}
</style>
""",
    unsafe_allow_html=True,
)


# =============================
# SESSION STATE
# =============================
if "view" not in st.session_state:
    st.session_state.view = "home"

if "movie_id" not in st.session_state:
    st.session_state.movie_id = None


# =============================
# ROUTING
# =============================
def goto_home():
    st.session_state.view = "home"
    st.session_state.movie_id = None
    st.rerun()


def goto_details(mid):
    st.session_state.view = "details"
    st.session_state.movie_id = mid
    st.rerun()


# =============================
# API HELPER
# =============================
@st.cache_data(ttl=30)
def api_get(path, params=None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=20)

        if r.status_code != 200:
            return None

        return r.json()

    except:
        return None


# =============================
# GRID VIEW
# =============================
def poster_grid(movies, cols=6, key="grid"):

    if not movies:
        st.info("No movies found.")
        return

    rows = (len(movies) + cols - 1) // cols
    idx = 0

    for r in range(rows):

        colset = st.columns(cols)

        for c in range(cols):

            if idx >= len(movies):
                break

            m = movies[idx]
            idx += 1

            with colset[c]:

                if m.get("poster_url"):
                    st.image(m["poster_url"], width=220)
                else:
                    st.write("🖼️ No Image")

                if st.button(
                    "Open",
                    key=f"{key}_{r}_{c}_{idx}"
                ):
                    goto_details(m["tmdb_id"])

                st.markdown(
                    f"<div class='movie-title'>{m['title']}</div>",
                    unsafe_allow_html=True
                )


# =============================
# SIDEBAR
# =============================
with st.sidebar:

    st.markdown("## 🎬 Menu")

    if st.button("🏠 Home"):
        goto_home()

    st.divider()

    category = st.selectbox(
        "Home Category",
        ["trending", "popular", "top_rated", "now_playing", "upcoming"]
    )

    grid_cols = st.slider("Grid Columns", 4, 8, 6)


# =============================
# HEADER
# =============================
st.title("🎬 Movie Recommender System")

st.markdown(
    "<div class='small'>Search → Select → Get Recommendations</div>",
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# HOME PAGE
# =====================================================
if st.session_state.view == "home":

    query = st.text_input("Search Movie")

    st.divider()

    # ---------- SEARCH ----------
    if query.strip():

        data = api_get("/tmdb/search", {"query": query})

        if not data:
            st.error("Search Failed")
            st.stop()

        results = data.get("results", [])

        cards = []

        for m in results[:24]:

            if not m.get("id"):
                continue

            cards.append({
                "tmdb_id": m["id"],
                "title": m.get("title"),
                "poster_url": f"{TMDB_IMG}{m['poster_path']}" if m.get("poster_path") else None
            })

        st.markdown("### 🔍 Results")
        poster_grid(cards, grid_cols, "search")

        st.stop()


    # ---------- HOME FEED ----------
    st.markdown(f"### 🏠 {category.title()} Movies")

    home = api_get("/home", {"category": category, "limit": 24})

    if not home:
        st.error("Home Feed Error")
        st.stop()

    poster_grid(home, grid_cols, "home")


# =====================================================
# DETAILS PAGE
# =====================================================
elif st.session_state.view == "details":

    mid = st.session_state.movie_id

    if not mid:
        goto_home()


    top1, top2 = st.columns([3,1])

    with top1:
        st.markdown("### 📄 Movie Details")

    with top2:
        if st.button("← Back"):
            goto_home()


    # ---------- DETAILS ----------
    data = api_get(f"/movie/id/{mid}")

    if not data:
        st.error("Details Failed")
        st.stop()


    left, right = st.columns([1,2.3])


    with left:

        st.markdown("<div class='card'>", unsafe_allow_html=True)

        if data.get("poster_url"):
            st.image(data["poster_url"], width=260)
        else:
            st.write("No Poster")

        st.markdown("</div>", unsafe_allow_html=True)


    with right:

        st.markdown("<div class='card'>", unsafe_allow_html=True)

        st.markdown(f"## {data['title']}")

        release = data.get("release_date","-")

        genres = ", ".join([g["name"] for g in data.get("genres",[])])

        st.markdown(f"<div class='small'>Release: {release}</div>",unsafe_allow_html=True)

        st.markdown(f"<div class='small'>Genres: {genres}</div>",unsafe_allow_html=True)

        st.divider()

        st.write(data.get("overview","No Overview"))

        st.markdown("</div>", unsafe_allow_html=True)


    # ---------- BACKDROP ----------
    if data.get("backdrop_url"):

        st.markdown("### 🌄 Backdrop")

        st.image(data["backdrop_url"], width=900)


    st.divider()

    st.markdown("### ✅ Recommendations")


    # ---------- RECOMMEND ----------
    bundle = api_get(
        "/movie/search",
        {
            "query": data["title"],
            "tfidf_top_n":12,
            "genre_limit":12
        }
    )


    if not bundle:
        st.warning("No Recommendations")
        st.stop()


    # TF-IDF
    st.markdown("#### 🔎 Similar Movies")

    tfidf_cards = []

    for x in bundle.get("tfidf_recommendations",[]):

        tmdb = x.get("tmdb")

        if tmdb and tmdb.get("tmdb_id"):

            tfidf_cards.append({
                "tmdb_id": tmdb["tmdb_id"],
                "title": tmdb["title"],
                "poster_url": tmdb["poster_url"]
            })


    poster_grid(tfidf_cards, grid_cols, "tfidf")


    # Genre
    st.markdown("#### 🎭 Same Genre")

    poster_grid(
        bundle.get("genre_recommendations",[]),
        grid_cols,
        "genre"
    )

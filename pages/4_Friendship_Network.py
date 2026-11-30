"""
Friendship Network Analysis — Streamlit portfolio page
Dataset: Friendship Network in a College Class (10 students, 16 friendships)
"""

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st
from networkx.algorithms import community

st.set_page_config(page_title="Friendship Network", layout="wide")

# ---------------------------------------------------------------------------
# 1. Data
# ---------------------------------------------------------------------------
NODES = ["Alice", "Bob", "Charlie", "Diana", "Eve",
         "Frank", "Grace", "Hannah", "Ian", "Jack"]

EDGES = [
    ("Alice", "Bob"), ("Alice", "Charlie"), ("Bob", "Charlie"),
    ("Charlie", "Diana"), ("Diana", "Eve"), ("Bob", "Diana"),
    ("Frank", "Eve"), ("Eve", "Ian"), ("Diana", "Ian"),
    ("Ian", "Grace"), ("Grace", "Hannah"), ("Hannah", "Jack"),
    ("Grace", "Jack"), ("Charlie", "Frank"), ("Alice", "Eve"),
    ("Bob", "Jack"),
]


@st.cache_data
def build_metrics():
    """Build the graph and compute every metric used on this page."""
    G = nx.Graph()
    G.add_nodes_from(NODES)
    G.add_edges_from(EDGES)

    degree = dict(G.degree())
    betweenness = nx.betweenness_centrality(G)
    closeness = nx.closeness_centrality(G)
    eigenvector = nx.eigenvector_centrality(G, max_iter=1000)

    df = pd.DataFrame({
        "Degree": degree,
        "Betweenness": betweenness,
        "Closeness": closeness,
        "Eigenvector": eigenvector,
    })

    # Influence score: average of the four measures, each scaled 0–1 by its max
    scaled = df / df.max()
    df["Influence Score"] = scaled.mean(axis=1)
    df = df.sort_values("Influence Score", ascending=False)

    # Community detection: greedy modularity (Clauset–Newman–Moore)
    comms = community.greedy_modularity_communities(G)
    comms = [sorted(c) for c in comms]
    modularity = community.modularity(G, comms)

    return df, comms, modularity


df, communities, modularity = build_metrics()
G = nx.Graph()
G.add_nodes_from(NODES)
G.add_edges_from(EDGES)
pos = nx.spring_layout(G, seed=7)  # fixed seed -> same layout every run
most_influential = df.index[0]

COMMUNITY_COLORS = ["#4C78A8", "#54A24B", "#B279A2"]
INFLUENCER_COLOR = "#E45756"


def draw(node_colors, sizes=None, title=""):
    fig, ax = plt.subplots(figsize=(7, 5))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#999999", width=1.5)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=node_colors,
                           node_size=sizes or 1200, edgecolors="white",
                           linewidths=2)
    nx.draw_networkx_labels(G, pos, ax=ax, font_size=9, font_color="white",
                            font_weight="bold")
    ax.set_title(title)
    ax.axis("off")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
st.title("Friendship Network in a College Class")
st.markdown(
    "Social network analysis of **10 students** and **16 friendships** "
    "(the dataset header says 10 connections, but 16 edges are listed; all 16 "
    "are used here). Built with `networkx`."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Students", G.number_of_nodes())
c2.metric("Friendships", G.number_of_edges())
c3.metric("Density", f"{nx.density(G):.2f}")
c4.metric("Avg. clustering", f"{nx.average_clustering(G):.2f}")

# --- 1. Visualize -----------------------------------------------------------
st.header("1. Network Visualization")
col_a, col_b = st.columns([3, 2])
with col_a:
    st.pyplot(draw(["#4C78A8"] * len(NODES), title="Friendship network"))
with col_b:
    st.markdown("""
**Findings**
- Every student is connected; there are no isolated people.
- Density is 0.36, so about a third of all possible friendships exist.
- The network has a dense left side (Alice, Bob, Charlie, Diana, Eve) and a
  smaller cluster on the right (Grace, Hannah, Jack).
- The right cluster connects to the rest through only two bridges:
  **Ian – Grace** and **Bob – Jack**.
""")

# --- 2. Degree --------------------------------------------------------------
st.header("2. Degree Analysis")
col_a, col_b = st.columns([3, 2])
with col_a:
    deg_sorted = df["Degree"].sort_values(ascending=True)
    max_deg = deg_sorted.max()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(deg_sorted.index, deg_sorted.values,
            color=["#E45756" if v == max_deg else "#4C78A8" for v in deg_sorted])
    ax.set_xlabel("Number of friends (degree)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    st.pyplot(fig)
with col_b:
    top = df.index[df["Degree"] == max_deg].tolist()
    st.markdown(f"""
**Findings**
- Highest degree: **{", ".join(top)}**, tied with **{max_deg}** friends each.
- Lowest degree: **Frank** and **Hannah**, with 2 friends each.
- Degree alone can't pick a single most-connected person, so the next
  sections use centrality to break the tie.
""")

# --- 3. Centrality ----------------------------------------------------------
st.header("3. Centrality Measures")
st.dataframe(
    df[["Degree", "Betweenness", "Closeness", "Eigenvector"]]
    .sort_values("Betweenness", ascending=False)
    .style.format({"Betweenness": "{:.3f}", "Closeness": "{:.3f}",
                   "Eigenvector": "{:.3f}"})
    .highlight_max(subset=["Betweenness", "Closeness", "Eigenvector"],
                   color="#f8d7da"),
    width="stretch",
)
st.markdown("""
**Findings**
- **Betweenness** (how often someone sits on the shortest path between two
  others): **Bob (0.250)** is highest. His friendship with Jack is one of only
  two links into the Grace/Hannah/Jack group. **Ian (0.176)** and
  **Jack (0.167)** come next because they are also bridge people.
- **Closeness** (how few steps someone needs to reach everyone): **Bob (0.643)**
  is highest, followed by Diana and Ian (0.600). Bob can reach anyone in the class
  quickly.
- **Hannah** has betweenness 0. No shortest path runs through her, and she has
  the lowest closeness (0.409), so she is on the edge of the network.
- **Eigenvector** (being connected to well-connected people) is highest for
  **Diana**, who sits inside the dense core.
""")

# --- 4. Communities ---------------------------------------------------------
st.header("4. Community Detection")
node_comm = {n: i for i, c in enumerate(communities) for n in c}
col_a, col_b = st.columns([3, 2])
with col_a:
    st.pyplot(draw([COMMUNITY_COLORS[node_comm[n] % 3] for n in G.nodes()],
                   title="Friendship groups (greedy modularity)"))
with col_b:
    st.markdown("**Algorithm:** Greedy modularity maximization "
                "(Clauset–Newman–Moore).")
    for i, c in enumerate(communities):
        st.markdown(
            f"<span style='color:{COMMUNITY_COLORS[i % 3]};font-weight:bold'>"
            f"● Group {i + 1}:</span> {', '.join(c)}",
            unsafe_allow_html=True)
    st.markdown(f"""
**Modularity:** {modularity:.3f}

**Findings**
- The class splits into **3 friendship groups**. (The Louvain algorithm finds
  the same three groups.)
- Group 1 (Alice, Bob, Charlie, Frank) includes the tight Alice–Bob–Charlie
  triangle.
- Group 2 (Diana, Eve, Ian) forms a triangle in the middle of the network.
- Group 3 (Grace, Hannah, Jack) is a closed triangle with only two links out,
  so it is the most separate group.
- A positive modularity means there are more friendships inside groups than
  random chance would predict.
""")

# --- 5. Influence -----------------------------------------------------------
st.header("5. Most Influential Person")
col_a, col_b = st.columns([3, 2])
with col_a:
    colors = [INFLUENCER_COLOR if n == most_influential else "#9AA5B1"
              for n in G.nodes()]
    sizes = [400 + 2500 * df.loc[n, "Influence Score"] ** 2 for n in G.nodes()]
    st.pyplot(draw(colors, sizes,
                   title=f"Most influential: {most_influential} (red); "
                         "node size = influence score"))
with col_b:
    st.dataframe(df[["Influence Score"]].style.format("{:.3f}"),
                 width="stretch")
st.markdown(f"""
**How influence is measured:** each person's degree, betweenness, closeness and
eigenvector centrality are scaled from 0 to 1 and then averaged. A person who
ranks high on every measure has the best position to spread information.

**Finding: {most_influential} is the most influential person.** He ties for the
most friends, has the highest betweenness and the highest closeness, and is
near the top in eigenvector centrality. Information that starts with Bob
reaches the whole class quickly. He also connects directly to the separate
Grace/Hannah/Jack group through Jack. To spread an announcement through this
class, Bob is the person to tell first.
""")

st.header("Summary")
st.markdown("""
- **Most connected (degree):** Bob, Charlie, Diana and Eve tied with 4 friends each.
- **Key bridge (betweenness):** Bob, followed by Ian and Jack.
- **Fastest reach (closeness):** Bob.
- **Communities:** 3 groups: {Alice, Bob, Charlie, Frank}, {Diana, Eve, Ian},
  {Grace, Hannah, Jack}.
- **Most influential:** **Bob**.
- **Most peripheral:** Hannah, with the fewest friends and no bridging role.
""")

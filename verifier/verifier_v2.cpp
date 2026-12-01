// OBSERVACAO IMPORTANTE
// DO JEITO QUE ESTA, essa verificação SÓ FUNCIONA SE OS PESOS DAS ARESTAS FOREM
// ÚNICOS!!!!!

#include "verifier_v2.hpp"
#include "median_table.hpp"
#include "../common/work_stats.hpp"
// #include "../boruvka/boruvka.hpp"
// #include "../graph_utils/graph_utils.hpp"
// #include "../kruskal/kruskal.hpp"
#include "../lca/lca.hpp"
// #include "../prim/prim.hpp"
// #include "../union_find/union_find.hpp"

#include <cassert>
#include <iostream>
#include <limits>
#include <numeric>
#include <tuple>
#include <utility>
#include <vector>

using namespace std;

// A few macros and functions that are useful for debugging
#define TRACE(x)
#define WATCH(x) TRACE(cout << #x " = " << x << endl)
#define PRINT(x) TRACE(printf(x))
#define WATCHR(a, b)                                                           \
	TRACE(for (auto c = a; c != b;) cout << *(c++) << " "; cout << endl)
#define WATCHC(V)                                                              \
	TRACE({                                                                    \
		cout << #V " = ";                                                      \
		WATCHR(V.begin(), V.end());                                            \
	})

// Logica para imprimir tuplas com o operator <<
template <size_t n, typename... T>
typename std::enable_if<(n >= sizeof...(T))>::type
	print_tuple(std::ostream&, const std::tuple<T...>&)
{
}

template <size_t n, typename... T>
typename std::enable_if<(n < sizeof...(T))>::type
	print_tuple(std::ostream& os, const std::tuple<T...>& tup)
{
	if (n != 0) os << ", ";
	os << std::get<n>(tup);
	print_tuple<n + 1>(os, tup);
}

template <typename... T>
std::ostream& operator<<(std::ostream& os, const std::tuple<T...>& tup)
{
	os << "[";
	print_tuple<0>(os, tup);
	return os << "]";
}
// End of debugging macros and functions

namespace {

struct VerifierEdge {
	int from;
	int to;
	int cost;
};

inline int edge_from(const tuple<int, int, int, int>& e) { return get<0>(e); }
inline int edge_to(const tuple<int, int, int, int>& e) { return get<1>(e); }
inline int edge_cost(const tuple<int, int, int, int>& e) { return get<2>(e); }

inline int edge_from(const Edge& e) { return e.from; }
inline int edge_to(const Edge& e) { return e.to; }
inline int edge_cost(const Edge& e) { return e.cost; }

inline int edge_from(const VerifierEdge& e) { return e.from; }
inline int edge_to(const VerifierEdge& e) { return e.to; }
inline int edge_cost(const VerifierEdge& e) { return e.cost; }

}  // namespace

// This function reduces any tree graph to a full branching tree version of it.
// Such reduction is made performing a strategy similar to the Boruvka
// algorithm. It is guaranteed that the size of the generated full branching
// tree has at most O(2 * n) vertices. Assumptions: We receive the edges of a
// proper Spanning Tree Complexity: O(n)
template <typename TreeEdge>
vector<VerifierEdge>
	fbt_reduction(const vector<TreeEdge>& edges,
				  int total_nodes)
{
	KKT_WORK_ADD(fbt_calls, 1);
	KKT_WORK_ADD(fbt_input_vertices, total_nodes);
	KKT_WORK_ADD(edge_materializations, edges.size());
	vector<VerifierEdge> active_edges;
	active_edges.reserve(edges.size());
	for (const auto& e : edges) {
		active_edges.push_back(VerifierEdge{edge_from(e), edge_to(e), edge_cost(e)});
	}
	vector<int> component_list(total_nodes);
	KKT_WORK_ADD(initialized_slots, total_nodes);
	KKT_WORK_ADD(fbt_vertex_visits, total_nodes);
	iota(component_list.begin(), component_list.end(), 0);

	// Every contraction creates fresh IDs, and a full branching tree has
	// fewer than 2n nodes. An ID is active in just one round, so these dense
	// arrays need no per-round clearing or hashing.
	const size_t capacity = 2 * static_cast<size_t>(total_nodes);
	vector<int> cheapest_edge(capacity, -1);
	vector<int> super_node_id(capacity, -1);
	vector<vector<int>> current_graph(capacity);
	KKT_WORK_ADD(initialized_slots, 3 * capacity);
	vector<int> dfs_stack;
	vector<VerifierEdge> new_edges;
	new_edges.reserve(capacity);
	int prox_node_id = total_nodes;

	while (component_list.size() > 1)
	{
		KKT_WORK_ADD(fbt_rounds, 1);
		KKT_WORK_ADD(fbt_round_vertices, component_list.size());
		KKT_WORK_ADD(fbt_round_edges, active_edges.size());
		KKT_WORK_ADD(fbt_edge_visits, 2 * active_edges.size());
		KKT_WORK_ADD(fbt_vertex_visits, 3 * component_list.size());
		for (int i = 0; i < static_cast<int>(active_edges.size()); ++i)
		{
			const int from = active_edges[i].from;
			const int to = active_edges[i].to;
			const int cost = active_edges[i].cost;
			if (cheapest_edge[from] == -1 ||
				cost < active_edges[cheapest_edge[from]].cost)
				cheapest_edge[from] = i;
			if (cheapest_edge[to] == -1 ||
				cost < active_edges[cheapest_edge[to]].cost)
				cheapest_edge[to] = i;
		}

		for (int node: component_list)
		{
			const VerifierEdge& edge = active_edges[cheapest_edge[node]];
			current_graph[edge.from].push_back(edge.to);
			current_graph[edge.to].push_back(edge.from);
		}

		vector<int> new_component_ids;
		new_component_ids.reserve(component_list.size() / 2);
		for (int start_id: component_list)
		{
			if (super_node_id[start_id] != -1) continue;
			int new_id = prox_node_id++;
			new_component_ids.push_back(new_id);
			super_node_id[start_id] = new_id;
			dfs_stack.push_back(start_id);
			while (!dfs_stack.empty())
			{
				int node = dfs_stack.back();
				dfs_stack.pop_back();
				KKT_WORK_ADD(fbt_vertex_visits, 1);
				for (int next: current_graph[node])
				{
					KKT_WORK_ADD(fbt_arc_visits, 1);
					if (super_node_id[next] != -1) continue;
					super_node_id[next] = new_id;
					dfs_stack.push_back(next);
				}
			}
		}

		for (int node: component_list)
		{
			const VerifierEdge& edge = active_edges[cheapest_edge[node]];
			new_edges.push_back(VerifierEdge{node, super_node_id[node], edge.cost});
			KKT_WORK_ADD(edge_materializations, 1);
		}

		vector<VerifierEdge> relevant_edges;
		relevant_edges.reserve(new_component_ids.size() - 1);
		for (const VerifierEdge& e: active_edges)
		{
			if (super_node_id[e.from] != super_node_id[e.to])
			{
				relevant_edges.push_back(
					VerifierEdge{super_node_id[e.to], super_node_id[e.from], e.cost});
				KKT_WORK_ADD(edge_materializations, 1);
			}
		}
		active_edges = std::move(relevant_edges);
		component_list = std::move(new_component_ids);
	}

	// Returning edges of the generated full-branching tree
	KKT_WORK_ADD(fbt_output_vertices, prox_node_id);
	return new_edges;
}

// Implementation of the tree_path_maxima problem solver.
// It is completely based on the D code that Torben
// Hagerup made available in his 2009 paper. It answers multiple queries and
// each query provides two nodes (a,b) and asks for the maximum edge
// on the path from (a, b) on the tree! (This is why it is called the
// tree-path-maxima problem)
//
// Queries are grouped by their lower endpoint in contiguous ranges. Each
// record stores its upper endpoint and the graph edge whose path it probes.
// Combining its one or two ancestor paths writes one maximum per graph edge.
// As before, the tree is full-branching and every query upper endpoint is a
// proper ancestor of the node whose range contains it.
//
// Complexity: O(n + m)
struct path_query {
	int upper, edge;
};

struct tree_path_maxima
{
	int height, n, root;
	vector<int> depth, D, maximum, median, P;
	const vector<size_t>& query_offsets;
	const vector<path_query>& queries;
	const vector<int>& child;
	const vector<int>& sibling;
	const vector<int>& weight;

	tree_path_maxima(int _root, const vector<int>& _child,
					 const vector<int>& _sibling, const vector<int>& _weight,
					 const vector<size_t>& _query_offsets,
					 const vector<path_query>& _queries, size_t graph_edges)
		: height(0), n(static_cast<int>(_child.size())),
		  root(_root), depth(n, 0), D(n, 0),
		  maximum(graph_edges, numeric_limits<int>::lowest()),
		  query_offsets(_query_offsets), queries(_queries), child(_child),
		  sibling(_sibling), weight(_weight)
	{
		KKT_WORK_ADD(initialized_slots, 2ULL * n + graph_edges);
	}

	void init(int u, int d)
	{
		KKT_WORK_ADD(path_init_vertices, 1);
		depth[u] = d;
		if (d > height) height = d;
		for (size_t i = query_offsets[u]; i < query_offsets[u + 1]; ++i) {
			KKT_WORK_ADD(path_query_visits, 1);
			D[u] |= 1 << depth[queries[i].upper];
		}
		for (int v = child[u]; v >= 0; v = sibling[v])
		{
			init(v, d + 1);
			D[u] |= D[v] & ~(1 << d);
		}
	}

	int down(int A, int B) { return B & (~(A | B) ^ (A + (A | ~B))); }

	void visit(int v, int S)
	{
		KKT_WORK_ADD(path_visit_vertices, 1);
		auto binary_search = [&](int w, int S) {
			KKT_WORK_ADD(path_binary_search_calls, 1);
			if (S == 0) return 0;
			int j = median[S];
			while (S != 1 << j)
			{
				KKT_WORK_ADD(path_binary_search_steps, 1);
				S &= (weight[P[j]] > w) ? ~((1 << j) - 1) : (1 << j) - 1;
				j = median[S];
			}
			return (weight[P[j]] > w) ? j : 0;
		};

		P[depth[v]] = v;
		int k = binary_search(weight[v], down(D[v], S));
		S = down(D[v], (S & ((1 << (k + 1)) - 1)) | (1 << depth[v]));
		for (size_t i = query_offsets[v]; i < query_offsets[v + 1]; ++i)
		{
			KKT_WORK_ADD(path_query_visits, 1);
			const auto& query = queries[i];
			const int node = P[median[down(1 << depth[query.upper], S)]];
			maximum[query.edge] = max(maximum[query.edge], weight[node]);
		}
		for (int z = child[v]; z >= 0; z = sibling[z]) visit(z, S);
	}

	const vector<int>& compute_answer()
	{
		init(root, 0);
		P = vector<int>(height + 1, 0);
		KKT_WORK_ADD(initialized_slots, height + 1);
		KKT_WORK_MAX(path_max_height, height);
		median = verifier_detail::median_table(height);
		visit(root, 0);
		return maximum;
	}
};

// This test_graph structure makes use of the tree_path_maxima for verifying
// a minimum spanning tree in linear time.
//
// Assumptions: It receives a vector of graph edges in the format
// (from, to, cost, id) and a spanning tree, using the same edge convention.
// It returns whether that spanning tree is a minimum spanning tree or not.
//
// Complexity: O(n + m)
template <typename QueryEdge>
struct test_graph
{
	// vamos transformar o conjunto de arestas no formato necessario para rodar
	// o tree_path_maxima
	//
	// O tree_path_maxima pede
	// 1 - Uma raiz
	// 2 - Um vetor child que liga um pai ate o seu filho mais a esquerda, ou -1
	// se for folha
	// 3 - Um vetor sibling, que indica para cada nó qual o "irmão"
	// da direita
	// 4 - Um vetor weight, que diz o peso que liga um determinado nó
	// ao seu pai
	// 5 - Além de tudo, isso precisa ser relativo a uma full
	// branching tree..
	// 6 - Vetor de arestas do grafo original
	int root, total_nodes;
	vector<int> child, sibling, weight;
	const vector<QueryEdge>& G;
	LCA lca;

	template <typename TreeEdge>
	test_graph(const vector<QueryEdge>& edges,
			   const vector<TreeEdge>& spanning_tree,
			   const int n) : G(edges)
	{
		auto fbt_mst = fbt_reduction(spanning_tree, n);
		KKT_WORK_ADD(verifier_edge_visits, 2 * fbt_mst.size());
		// Each edge already records child -> parent, and fresh parent IDs
		// increase monotonically. The last parent is therefore the root.
		total_nodes = n;
		for (const VerifierEdge& e: fbt_mst)
			total_nodes = max(total_nodes, e.to + 1);
		root = total_nodes - 1;
		child.assign(total_nodes, -1);
		sibling.assign(total_nodes, -1);
		weight.assign(total_nodes, -1);
		vector<vector<int>> adj(total_nodes);
		KKT_WORK_ADD(initialized_slots, 4ULL * total_nodes);
		for (const VerifierEdge& e: fbt_mst)
		{
			const int node = e.from;
			const int parent = e.to;
			const int cost = e.cost;
			sibling[node] = child[parent];
			child[parent] = node;
			weight[node] = cost;
			adj[parent].push_back(node);
		}
		lca = LCA(total_nodes, adj, root);
	}

	// This functions return all the F-heavy edges of a graph taking into
	// account the weights of some spanning tree, this is precisely
	// explained on the Karger-Klein-Tarjan' 1995 paper.
	vector<unsigned char> compute_heavy_marks()
	{
		int M = static_cast<int>(G.size());
		vector<size_t> query_offsets(static_cast<size_t>(total_nodes) + 1, 0);
		vector<path_query> queries;
		KKT_WORK_ADD(initialized_slots, query_offsets.size());
		{
			// Retain one LCA per graph edge while building its endpoint ranges.
			// This temporary is released before either tree traversal starts.
			vector<int> ancestors(G.size());
			KKT_WORK_ADD(initialized_slots, ancestors.size());
			KKT_WORK_ADD(verifier_edge_visits, G.size());
			for (int i = 0; i < M; ++i) {
				const int from = edge_from(G[i]), to = edge_to(G[i]);
				const int ancestor = ancestors[i] = lca.query(from, to);
				if (ancestor != from) {
					++query_offsets[from + 1];
					KKT_WORK_ADD(path_query_visits, 1);
				}
				if (ancestor != to) {
					++query_offsets[to + 1];
					KKT_WORK_ADD(path_query_visits, 1);
				}
			}
			KKT_WORK_ADD(verifier_vertex_visits, total_nodes);
			for (int i = 1; i <= total_nodes; ++i)
				query_offsets[i] += query_offsets[i - 1];
			queries.resize(query_offsets.back());
			KKT_WORK_ADD(initialized_slots, queries.size());
			vector<size_t> next_query = query_offsets;
			KKT_WORK_ADD(initialized_slots, next_query.size());
			KKT_WORK_ADD(verifier_edge_visits, G.size());
			for (int i = 0; i < M; ++i) {
				const int from = edge_from(G[i]), to = edge_to(G[i]);
				const int ancestor = ancestors[i];
				if (ancestor != from) {
					queries[next_query[from]++] = {ancestor, i};
					KKT_WORK_ADD(path_query_visits, 1);
				}
				if (ancestor != to) {
					queries[next_query[to]++] = {ancestor, i};
					KKT_WORK_ADD(path_query_visits, 1);
				}
			}
		}

		KKT_WORK_ADD(verifier_queries, queries.size());
		tree_path_maxima verifier(root, child, sibling, weight,
							  query_offsets, queries, G.size());
		const vector<int>& sol = verifier.compute_answer();
		vector<unsigned char> heavy_marks(G.size(), 0);
		KKT_WORK_ADD(initialized_slots, heavy_marks.size());

		KKT_WORK_ADD(verifier_edge_visits, G.size());
		for (int i = 0; i < M; ++i)
		{
			// A self-loop produced no ancestor query in the previous layout;
			// preserve its unmarked result instead of reading an empty path.
			if (edge_from(G[i]) != edge_to(G[i]) && sol[i] < edge_cost(G[i]))
				heavy_marks[i] = 1;
		}
		return heavy_marks;
	}
};

namespace {

// Exact O(n + m) constant-depth centroid pre-filter for tree verification.
// For any spanning tree T (including equal weights, negative weights, and
// INT_MIN): at each level d, picking the centroid c of every active component
// splits components to at most half their size. Any edge (u, v, w) whose
// endpoints fall in different subtrees of c has pathmax(u, v) = max(l[u], l[v])
// exactly; any edge in the same subtree has pathmax(u, v) <= max(l[u], l[v]),
// with equality whenever l[u] != l[v]. Only edges that tie on both component
// and label across all levels fall through to the full Hagerup verifier.
constexpr int kCentroidLevels = 4;

struct alignas(32) CentroidInfo {
	int label[kCentroidLevels];
	int comp[kCentroidLevels];
};

template <typename QueryEdge, typename TreeEdge>
vector<unsigned char>
	verify_tree_marks(const vector<QueryEdge>& graph,
					  const vector<TreeEdge>& spanning_tree,
					  const int n)
{
	if (n == 0 || graph.empty() || spanning_tree.empty()) {
		KKT_WORK_ADD(initialized_slots, graph.size());
		return vector<unsigned char>(graph.size(), 0);
	}
	KKT_WORK_ADD(verifier_tree_calls, 1);
	KKT_WORK_ADD(verifier_tree_vertices, n);
	KKT_WORK_ADD(verifier_tree_edges, graph.size());

	// For tiny trees or sparse query sets where linear centroid setup would
	// not amortize against m, go straight to FBT + LCA + Hagerup.
	if (n < 64 || static_cast<int>(spanning_tree.size()) != n - 1 ||
		graph.size() < 4ULL * static_cast<size_t>(n))
	{
		test_graph<QueryEdge> verifier(graph, spanning_tree, n);
		return verifier.compute_heavy_marks();
	}

	// Build flat CSR adjacency of the spanning tree in O(n).
	vector<int> head(static_cast<size_t>(n) + 1, 0);
	KKT_WORK_ADD(initialized_slots, head.size());
	KKT_WORK_ADD(verifier_edge_visits, spanning_tree.size());
	for (const auto& e : spanning_tree) {
		++head[static_cast<size_t>(edge_from(e)) + 1];
		++head[static_cast<size_t>(edge_to(e)) + 1];
	}
	for (int i = 1; i <= n; ++i) head[static_cast<size_t>(i)] += head[static_cast<size_t>(i - 1)];
	vector<int> cursor = head;
	const size_t two_tree_edges = 2ULL * spanning_tree.size();
	vector<int> adj_to(two_tree_edges);
	vector<int> adj_w(two_tree_edges);
	KKT_WORK_ADD(initialized_slots, cursor.size() + 2ULL * two_tree_edges);
	KKT_WORK_ADD(verifier_edge_visits, spanning_tree.size());
	for (const auto& e : spanning_tree) {
		const int u = edge_from(e), v = edge_to(e), w = edge_cost(e);
		const int pu = cursor[static_cast<size_t>(u)]++;
		adj_to[static_cast<size_t>(pu)] = v;
		adj_w[static_cast<size_t>(pu)] = w;
		const int pv = cursor[static_cast<size_t>(v)]++;
		adj_to[static_cast<size_t>(pv)] = u;
		adj_w[static_cast<size_t>(pv)] = w;
	}

	vector<CentroidInfo> info(static_cast<size_t>(n));
	vector<unsigned char> blocked(static_cast<size_t>(n), 0);
	vector<int> parent(static_cast<size_t>(n), -1);
	vector<int> sub(static_cast<size_t>(n), 0);
	vector<int> order;
	order.reserve(static_cast<size_t>(n));
	vector<int> seeds = {0};
	vector<int> next_seeds;
	KKT_WORK_ADD(initialized_slots, 4ULL * static_cast<size_t>(n));

	for (int d = 0; d < kCentroidLevels && !seeds.empty(); ++d) {
		next_seeds.clear();
		int next_cid = 1;
		for (int s : seeds) {
			if (blocked[static_cast<size_t>(s)]) continue;
			order.clear();
			parent[static_cast<size_t>(s)] = -1;
			order.push_back(s);
			for (size_t idx = 0; idx < order.size(); ++idx) {
				const int u = order[idx];
				KKT_WORK_ADD(verifier_vertex_visits, 1);
				for (int e = head[static_cast<size_t>(u)]; e < head[static_cast<size_t>(u) + 1]; ++e) {
					KKT_WORK_ADD(verifier_arc_visits, 1);
					const int nb = adj_to[static_cast<size_t>(e)];
					if (nb == parent[static_cast<size_t>(u)] || blocked[static_cast<size_t>(nb)]) continue;
					parent[static_cast<size_t>(nb)] = u;
					order.push_back(nb);
				}
			}
			const int sz = static_cast<int>(order.size());
			if (sz <= 1) {
				info[static_cast<size_t>(s)].comp[d] = 0;
				info[static_cast<size_t>(s)].label[d] = numeric_limits<int>::lowest();
				blocked[static_cast<size_t>(s)] = 1;
				continue;
			}
			int centroid = s;
			int best_max_part = sz;
			for (size_t idx = order.size(); idx-- > 0;) {
				const int u = order[idx];
				int sz_u = 1;
				int max_part = 0;
				for (int e = head[static_cast<size_t>(u)]; e < head[static_cast<size_t>(u) + 1]; ++e) {
					const int nb = adj_to[static_cast<size_t>(e)];
					if (nb == parent[static_cast<size_t>(u)] || blocked[static_cast<size_t>(nb)]) continue;
					const int child_sz = sub[static_cast<size_t>(nb)];
					sz_u += child_sz;
					if (child_sz > max_part) max_part = child_sz;
				}
				sub[static_cast<size_t>(u)] = sz_u;
				const int up_part = sz - sz_u;
				if (up_part > max_part) max_part = up_part;
				if (max_part < best_max_part) {
					best_max_part = max_part;
					centroid = u;
				}
			}

			info[static_cast<size_t>(centroid)].comp[d] = 0;
			info[static_cast<size_t>(centroid)].label[d] = numeric_limits<int>::lowest();
			blocked[static_cast<size_t>(centroid)] = 1;

			for (int e = head[static_cast<size_t>(centroid)];
				 e < head[static_cast<size_t>(centroid) + 1]; ++e)
			{
				const int nb = adj_to[static_cast<size_t>(e)];
				if (blocked[static_cast<size_t>(nb)]) continue;
				const int cid = next_cid++;
				info[static_cast<size_t>(nb)].comp[d] = cid;
				info[static_cast<size_t>(nb)].label[d] = adj_w[static_cast<size_t>(e)];
				parent[static_cast<size_t>(nb)] = centroid;
				order.clear();
				order.push_back(nb);
				for (size_t idx = 0; idx < order.size(); ++idx) {
					const int u = order[idx];
					const int lu = info[static_cast<size_t>(u)].label[d];
					KKT_WORK_ADD(verifier_vertex_visits, 1);
					for (int e2 = head[static_cast<size_t>(u)];
						 e2 < head[static_cast<size_t>(u) + 1]; ++e2)
					{
						KKT_WORK_ADD(verifier_arc_visits, 1);
						const int nx = adj_to[static_cast<size_t>(e2)];
						if (nx == parent[static_cast<size_t>(u)] || blocked[static_cast<size_t>(nx)]) continue;
						parent[static_cast<size_t>(nx)] = u;
						info[static_cast<size_t>(nx)].comp[d] = cid;
						const int ew = adj_w[static_cast<size_t>(e2)];
						info[static_cast<size_t>(nx)].label[d] = lu > ew ? lu : ew;
						order.push_back(nx);
					}
				}
				if (order.size() >= 2 && d + 1 < kCentroidLevels) {
					next_seeds.push_back(nb);
				}
			}
		}
		seeds.swap(next_seeds);
	}

	const size_t m = graph.size();
	vector<unsigned char> heavy_marks(m, 0);
	vector<VerifierEdge> unresolved;
	vector<size_t> unresolved_pos;
	KKT_WORK_ADD(initialized_slots, m);
	KKT_WORK_ADD(verifier_edge_visits, m);

	constexpr size_t kPrefetchDist = 16;
	for (size_t i = 0; i < m; ++i) {
		if (i + kPrefetchDist < m) {
			__builtin_prefetch(&info[static_cast<size_t>(edge_from(graph[i + kPrefetchDist]))]);
			__builtin_prefetch(&info[static_cast<size_t>(edge_to(graph[i + kPrefetchDist]))]);
		}
		const int u = edge_from(graph[i]);
		const int v = edge_to(graph[i]);
		if (u == v) continue;
		const int w = edge_cost(graph[i]);
		const CentroidInfo& iu = info[static_cast<size_t>(u)];
		const CentroidInfo& iv = info[static_cast<size_t>(v)];
		bool resolved = false;
		for (int d = 0; d < kCentroidLevels; ++d) {
			const int lu = iu.label[d];
			const int lv = iv.label[d];
			const int mx = lu > lv ? lu : lv;
			if (w > mx) {
				heavy_marks[i] = 1;
				resolved = true;
				break;
			}
			if (iu.comp[d] != iv.comp[d] || lu != lv) {
				resolved = true;
				break;
			}
		}
		if (!resolved) {
			unresolved.push_back(VerifierEdge{u, v, w});
			unresolved_pos.push_back(i);
			KKT_WORK_ADD(edge_materializations, 1);
		}
	}

	if (!unresolved.empty()) {
		test_graph<VerifierEdge> verifier(unresolved, spanning_tree, n);
		const auto sub_marks = verifier.compute_heavy_marks();
		KKT_WORK_ADD(verifier_edge_visits, sub_marks.size());
		for (size_t j = 0; j < sub_marks.size(); ++j) {
			if (sub_marks[j]) heavy_marks[unresolved_pos[j]] = 1;
		}
	}
	return heavy_marks;
}

unordered_set<int>
	heavy_edge_ids(const vector<tuple<int, int, int, int>>& graph,
				   const vector<unsigned char>& marks)
{
	unordered_set<int> result;
	KKT_WORK_ADD(verifier_edge_visits, graph.size());
	for (size_t i = 0; i < graph.size(); ++i) {
		if (!marks[i]) continue;
		result.insert(get<3>(graph[i]));
		KKT_WORK_ADD(hash_insert_items, 1);
	}
	return result;
}

}  // namespace

unordered_set<int>
	verify_mst(const vector<tuple<int, int, int, int>>& graph,
			   const vector<tuple<int, int, int, int>>& spanning_tree,
			   const int n)
{
	return heavy_edge_ids(graph, verify_tree_marks(graph, spanning_tree, n));
}

template <typename QueryEdge, typename ForestEdge>
vector<unsigned char>
	heavy_edge_marks_impl(const vector<QueryEdge>& graph,
						  const vector<ForestEdge>& general_graph,
						  const int n)
{
	KKT_WORK_ADD(verifier_calls, 1);
	KKT_WORK_ADD(verifier_vertices, n);
	KKT_WORK_ADD(verifier_edges, graph.size());
	KKT_WORK_ADD(verifier_forest_edges, general_graph.size());
	if (n == 0 || graph.empty() || general_graph.empty()) {
		KKT_WORK_ADD(initialized_slots, graph.size());
		return vector<unsigned char>(graph.size(), 0);
	}
	int total_number_of_edges = static_cast<int>(general_graph.size());

	// Checking that the general_graph does not have too many edges.
	assert(total_number_of_edges <= n - 1);

	// This is the case in which the forest that we receive is actually a tree.
	if (static_cast<int>(general_graph.size()) == n - 1)
	{
		KKT_WORK_ADD(verifier_components, 1);
		return verify_tree_marks(graph, general_graph, n);
	}

	// Given that the general graph is a forest of the graph, we will break it
	// into its tree components. Shallow or tiny trees (bounded depth <= 32)
	// are verified in-place via parent climbing during the single edge scan,
	// avoiding per-component heap allocations and FBT/LCA setup while staying
	// strictly O(1) per query. Larger deep trees are compacted into flat CSR
	// slices and verified via verify_tree_marks.
	vector<int> adj_head(static_cast<size_t>(n) + 1, 0);
	KKT_WORK_ADD(initialized_slots, adj_head.size());
	KKT_WORK_ADD(verifier_edge_visits, general_graph.size());
	for (const auto& edg : general_graph) {
		++adj_head[static_cast<size_t>(edge_from(edg)) + 1];
		++adj_head[static_cast<size_t>(edge_to(edg)) + 1];
	}
	for (int i = 1; i <= n; ++i) {
		adj_head[static_cast<size_t>(i)] += adj_head[static_cast<size_t>(i - 1)];
	}
	vector<int> adj_cursor = adj_head;
	const size_t two_forest_edges = 2ULL * general_graph.size();
	vector<int> adj_to(two_forest_edges);
	vector<int> adj_w(two_forest_edges);
	KKT_WORK_ADD(initialized_slots, adj_cursor.size() + 2ULL * two_forest_edges);
	KKT_WORK_ADD(verifier_edge_visits, general_graph.size());
	for (const auto& edg : general_graph) {
		const int u = edge_from(edg), v = edge_to(edg), w = edge_cost(edg);
		const int pu = adj_cursor[static_cast<size_t>(u)]++;
		adj_to[static_cast<size_t>(pu)] = v;
		adj_w[static_cast<size_t>(pu)] = w;
		const int pv = adj_cursor[static_cast<size_t>(v)]++;
		adj_to[static_cast<size_t>(pv)] = u;
		adj_w[static_cast<size_t>(pv)] = w;
	}

	struct alignas(16) ForestNode {
		int comp_id;
		int parent;
		int pw;
		int depth;
	};
	vector<ForestNode> fnode(static_cast<size_t>(n), ForestNode{-1, -1, 0, 0});
	KKT_WORK_ADD(initialized_slots, static_cast<size_t>(n));

	int next_comp_id = 0;
	int isolated_count = 0;
	int num_deep = 0;
	vector<int> comp_deep_id;
	vector<int> deep_comp_n;
	vector<size_t> deep_tree_off;
	vector<VerifierEdge> deep_tree_edges;
	vector<int> node_mapping;
	vector<int> bfs_queue;

	KKT_WORK_ADD(verifier_vertex_visits, n);
	for (int start = 0; start < n; ++start) {
		if (fnode[static_cast<size_t>(start)].comp_id != -1) continue;
		if (adj_head[static_cast<size_t>(start)] ==
			adj_head[static_cast<size_t>(start) + 1])
		{
			++isolated_count;
			continue;
		}
		const int cid = next_comp_id++;
		fnode[static_cast<size_t>(start)] = ForestNode{cid, -1, 0, 0};
		bfs_queue.clear();
		bfs_queue.push_back(start);
		for (size_t qidx = 0; qidx < bfs_queue.size(); ++qidx) {
			const int u = bfs_queue[qidx];
			const int next_depth = fnode[static_cast<size_t>(u)].depth + 1;
			for (int e = adj_head[static_cast<size_t>(u)];
				 e < adj_head[static_cast<size_t>(u) + 1]; ++e)
			{
				KKT_WORK_ADD(verifier_arc_visits, 1);
				const int nb = adj_to[static_cast<size_t>(e)];
				if (fnode[static_cast<size_t>(nb)].comp_id != -1) continue;
				fnode[static_cast<size_t>(nb)] =
					ForestNode{cid, u, adj_w[static_cast<size_t>(e)], next_depth};
				bfs_queue.push_back(nb);
			}
		}

		const int sz = static_cast<int>(bfs_queue.size());
		const int max_depth = fnode[static_cast<size_t>(bfs_queue.back())].depth;
		const bool is_inline =
			(max_depth <= 2) || (sz <= 32) || (sz <= 128 && max_depth <= 16);
		if (is_inline) {
			comp_deep_id.push_back(-1);
		} else {
			if (num_deep == 0) {
				node_mapping.resize(static_cast<size_t>(n));
				KKT_WORK_ADD(initialized_slots, static_cast<size_t>(n));
				deep_tree_off.push_back(0);
			}
			const int did = num_deep++;
			comp_deep_id.push_back(did);
			deep_comp_n.push_back(sz);
			KKT_WORK_ADD(verifier_vertex_visits, static_cast<size_t>(sz));
			for (int local = 0; local < sz; ++local) {
				node_mapping[static_cast<size_t>(bfs_queue[static_cast<size_t>(local)])] =
					local;
			}
			for (int local = 1; local < sz; ++local) {
				const int v = bfs_queue[static_cast<size_t>(local)];
				const ForestNode& fn = fnode[static_cast<size_t>(v)];
				deep_tree_edges.push_back(
					VerifierEdge{local, node_mapping[static_cast<size_t>(fn.parent)], fn.pw});
				KKT_WORK_ADD(edge_materializations, 1);
			}
			deep_tree_off.push_back(deep_tree_edges.size());
		}
	}
	(void)isolated_count;
	KKT_WORK_ADD(verifier_components,
				 static_cast<uint64_t>(next_comp_id + isolated_count));

	const size_t m = graph.size();
	vector<unsigned char> heavy_marks(m, 0);
	KKT_WORK_ADD(initialized_slots, m);
	KKT_WORK_ADD(verifier_edge_visits, m);

	auto is_heavy_inline = [&](int a, int b, int w) -> bool {
		int da = fnode[static_cast<size_t>(a)].depth;
		int db = fnode[static_cast<size_t>(b)].depth;
		while (da > db) {
			const ForestNode& na = fnode[static_cast<size_t>(a)];
			if (na.pw >= w) return false;
			a = na.parent;
			--da;
		}
		while (db > da) {
			const ForestNode& nb = fnode[static_cast<size_t>(b)];
			if (nb.pw >= w) return false;
			b = nb.parent;
			--db;
		}
		while (a != b) {
			const ForestNode& na = fnode[static_cast<size_t>(a)];
			const ForestNode& nb = fnode[static_cast<size_t>(b)];
			if (na.pw >= w || nb.pw >= w) return false;
			a = na.parent;
			b = nb.parent;
		}
		return true;
	};

	constexpr size_t kPrefetchDist = 16;
	if (num_deep == 0) {
		for (size_t pos = 0; pos < m; ++pos) {
			if (pos + kPrefetchDist < m) {
				__builtin_prefetch(
					&fnode[static_cast<size_t>(edge_from(graph[pos + kPrefetchDist]))]);
				__builtin_prefetch(
					&fnode[static_cast<size_t>(edge_to(graph[pos + kPrefetchDist]))]);
			}
			const int u = edge_from(graph[pos]);
			const int v = edge_to(graph[pos]);
			const int cu = fnode[static_cast<size_t>(u)].comp_id;
			if (cu < 0 || cu != fnode[static_cast<size_t>(v)].comp_id || u == v) {
				continue;
			}
			if (is_heavy_inline(u, v, edge_cost(graph[pos]))) {
				heavy_marks[pos] = 1;
			}
		}
		return heavy_marks;
	}

	if (num_deep == 1) {
		vector<VerifierEdge> deep_queries;
		vector<size_t> deep_qpos;
		for (size_t pos = 0; pos < m; ++pos) {
			if (pos + kPrefetchDist < m) {
				__builtin_prefetch(
					&fnode[static_cast<size_t>(edge_from(graph[pos + kPrefetchDist]))]);
				__builtin_prefetch(
					&fnode[static_cast<size_t>(edge_to(graph[pos + kPrefetchDist]))]);
			}
			const int u = edge_from(graph[pos]);
			const int v = edge_to(graph[pos]);
			const int cu = fnode[static_cast<size_t>(u)].comp_id;
			if (cu < 0 || cu != fnode[static_cast<size_t>(v)].comp_id || u == v) {
				continue;
			}
			const int w = edge_cost(graph[pos]);
			if (comp_deep_id[static_cast<size_t>(cu)] < 0) {
				if (is_heavy_inline(u, v, w)) heavy_marks[pos] = 1;
			} else {
				deep_queries.push_back(
					VerifierEdge{node_mapping[static_cast<size_t>(u)],
								 node_mapping[static_cast<size_t>(v)], w});
				deep_qpos.push_back(pos);
				KKT_WORK_ADD(edge_materializations, 1);
			}
		}
		if (!deep_queries.empty()) {
			const auto component_marks =
				verify_tree_marks(deep_queries, deep_tree_edges, deep_comp_n[0]);
			KKT_WORK_ADD(verifier_edge_visits, component_marks.size());
			for (size_t j = 0; j < component_marks.size(); ++j) {
				if (component_marks[j]) heavy_marks[deep_qpos[j]] = 1;
			}
		}
		return heavy_marks;
	}

	struct StagedQuery {
		int u;
		int v;
		int w;
		int did;
		size_t pos;
	};
	vector<StagedQuery> staged;
	vector<size_t> qoff(static_cast<size_t>(num_deep) + 1, 0);
	KKT_WORK_ADD(initialized_slots, qoff.size());
	for (size_t pos = 0; pos < m; ++pos) {
		if (pos + kPrefetchDist < m) {
			__builtin_prefetch(
				&fnode[static_cast<size_t>(edge_from(graph[pos + kPrefetchDist]))]);
			__builtin_prefetch(
				&fnode[static_cast<size_t>(edge_to(graph[pos + kPrefetchDist]))]);
		}
		const int u = edge_from(graph[pos]);
		const int v = edge_to(graph[pos]);
		const int cu = fnode[static_cast<size_t>(u)].comp_id;
		if (cu < 0 || cu != fnode[static_cast<size_t>(v)].comp_id || u == v) {
			continue;
		}
		const int w = edge_cost(graph[pos]);
		const int did = comp_deep_id[static_cast<size_t>(cu)];
		if (did < 0) {
			if (is_heavy_inline(u, v, w)) heavy_marks[pos] = 1;
		} else {
			staged.push_back(StagedQuery{node_mapping[static_cast<size_t>(u)],
										 node_mapping[static_cast<size_t>(v)],
										 w, did, pos});
			++qoff[static_cast<size_t>(did) + 1];
			KKT_WORK_ADD(edge_materializations, 1);
		}
	}

	if (staged.empty()) return heavy_marks;

	for (int d = 1; d <= num_deep; ++d) {
		qoff[static_cast<size_t>(d)] += qoff[static_cast<size_t>(d - 1)];
	}
	vector<size_t> qcur = qoff;
	vector<VerifierEdge> qflat(staged.size());
	vector<size_t> qpos_flat(staged.size());
	KKT_WORK_ADD(initialized_slots, qcur.size() + 2ULL * staged.size());
	for (const auto& sq : staged) {
		const size_t idx = qcur[static_cast<size_t>(sq.did)]++;
		qflat[idx] = VerifierEdge{sq.u, sq.v, sq.w};
		qpos_flat[idx] = sq.pos;
	}

	vector<VerifierEdge> comp_tree;
	vector<VerifierEdge> comp_queries;
	KKT_WORK_ADD(verifier_vertex_visits, static_cast<size_t>(num_deep));
	for (int did = 0; did < num_deep; ++did) {
		const size_t qb = qoff[static_cast<size_t>(did)];
		const size_t qe = qoff[static_cast<size_t>(did) + 1];
		if (qb == qe) continue;
		const size_t tb = deep_tree_off[static_cast<size_t>(did)];
		const size_t te = deep_tree_off[static_cast<size_t>(did) + 1];
		comp_queries.assign(qflat.begin() + static_cast<ptrdiff_t>(qb),
							qflat.begin() + static_cast<ptrdiff_t>(qe));
		comp_tree.assign(deep_tree_edges.begin() + static_cast<ptrdiff_t>(tb),
						 deep_tree_edges.begin() + static_cast<ptrdiff_t>(te));
		const auto component_marks =
			verify_tree_marks(comp_queries, comp_tree, deep_comp_n[static_cast<size_t>(did)]);
		KKT_WORK_ADD(verifier_edge_visits, component_marks.size());
		for (size_t j = 0; j < component_marks.size(); ++j) {
			if (component_marks[j]) heavy_marks[qpos_flat[qb + j]] = 1;
		}
	}

	return heavy_marks;
}

vector<unsigned char>
	verifier_detail::heavy_edge_marks(const vector<tuple<int, int, int, int>>& graph,
									 const vector<tuple<int, int, int, int>>& general_graph,
									 const int n)
{
	return heavy_edge_marks_impl(graph, general_graph, n);
}

vector<unsigned char>
	verifier_detail::heavy_edge_marks(const vector<Edge>& graph,
									 const vector<Edge>& general_graph,
									 const int n)
{
	return heavy_edge_marks_impl(graph, general_graph, n);
}

unordered_set<int>
	verify_general_graph(const vector<tuple<int, int, int, int>>& graph,
						 const vector<tuple<int, int, int, int>>& general_graph,
						 const int n)
{
	return heavy_edge_ids(graph, verifier_detail::heavy_edge_marks(graph, general_graph, n));
}

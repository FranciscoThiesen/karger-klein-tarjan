// OBSERVACAO IMPORTANTE
// DO JEITO QUE ESTA, essa verificação SÓ FUNCIONA SE OS PESOS DAS ARESTAS FOREM
// ÚNICOS!!!!!

#include "verifier_v2.hpp"
#include "median_table.hpp"
#ifdef KKT_EXPERIMENT_COMPRESSED_QUERIES
#include "experimental_compressed_queries.hpp"
#endif
#ifdef KKT_EXPERIMENT_DEPTH_QUERIES
#ifndef KKT_EXPERIMENT_COMPRESSED_QUERIES
#error "Depth queries require the compressed verifier"
#endif
#include "experimental_depth_queries.hpp"
#endif
#ifdef KKT_EXPERIMENT_PREFIX_LABEL_DEPTH
#if !defined(KKT_EXPERIMENT_DEPTH_QUERIES) || !defined(KKT_EXPERIMENT_COMPRESSED_QUERIES)
#error "Prefix-label depth queries require the compressed depth verifier"
#endif
#include "experimental_prefix_label_depth.hpp"
#endif
#include "../common/edge.hpp"
#include "../common/work_stats.hpp"
#include "../common/phase_stats.hpp"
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

// This function reduces any tree graph to a full branching tree version of it.
// Such reduction is made performing a strategy similar to the Boruvka
// algorithm. It is guaranteed that the size of the generated full branching
// tree has at most O(2 * n) vertices. Assumptions: We receive the edges of a
// proper Spanning Tree Complexity: O(n)
vector<tuple<int, int, int, int>>
	fbt_reduction(const vector<tuple<int, int, int, int>>& edges,
				  int total_nodes)
{
	KKT_PHASE(fbt);
	KKT_WORK_ADD(fbt_calls, 1);
	KKT_WORK_ADD(fbt_input_vertices, total_nodes);
	KKT_WORK_ADD(edge_materializations, edges.size());
	vector<tuple<int, int, int, int>> active_edges = edges;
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
	vector<tuple<int, int, int, int>> new_edges;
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
			int from, to, cost;
			tie(from, to, cost, ignore) = active_edges[i];
			if (cheapest_edge[from] == -1 ||
				cost < get<2>(active_edges[cheapest_edge[from]]))
				cheapest_edge[from] = i;
			if (cheapest_edge[to] == -1 ||
				cost < get<2>(active_edges[cheapest_edge[to]]))
				cheapest_edge[to] = i;
		}

		for (int node: component_list)
		{
			const auto& edge = active_edges[cheapest_edge[node]];
			int from = get<0>(edge), to = get<1>(edge);
			current_graph[from].push_back(to);
			current_graph[to].push_back(from);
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
			const auto& edge = active_edges[cheapest_edge[node]];
			new_edges.emplace_back(node, super_node_id[node],
								   get<2>(edge), get<3>(edge));
			KKT_WORK_ADD(edge_materializations, 1);
		}

		vector<tuple<int, int, int, int>> relevant_edges;
		relevant_edges.reserve(new_component_ids.size() - 1);
		for (const auto& e: active_edges)
		{
			int from, to, cost, id;
			tie(from, to, cost, id) = e;
			if (super_node_id[from] != super_node_id[to])
			{
				relevant_edges.emplace_back(super_node_id[to],
											 super_node_id[from], cost, id);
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
namespace {

// Query records can be tuples or KKT's Edge storage. Static overloads keep
// both paths allocation-free without assuming compatible object layouts.
int query_from(const tuple<int, int, int, int>& edge) { return get<0>(edge); }
int query_to(const tuple<int, int, int, int>& edge) { return get<1>(edge); }
int query_cost(const tuple<int, int, int, int>& edge) { return get<2>(edge); }
int query_from(const Edge& edge) { return edge.from; }
int query_to(const Edge& edge) { return edge.to; }
int query_cost(const Edge& edge) { return edge.cost; }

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
#ifdef KKT_EXPERIMENT_PREFIX_LABEL_DEPTH
	verifier_detail::prefix_label_depth_lca lca;
#elif defined(KKT_EXPERIMENT_DEPTH_QUERIES)
	verifier_detail::depth_lca lca;
#else
	LCA lca;
#endif

	test_graph(const vector<QueryEdge>& edges,
			   const vector<tuple<int, int, int, int>>& spanning_tree,
			   const int n) : G(edges)
	{
		KKT_PHASE(tree_setup);
		auto fbt_mst = fbt_reduction(spanning_tree, n);
		KKT_WORK_ADD(verifier_edge_visits, 2 * fbt_mst.size());
		// Each tuple already records child -> parent, and fresh parent IDs
		// increase monotonically. The last parent is therefore the root.
		total_nodes = n;
		for (const auto& e: fbt_mst)
			total_nodes = max(total_nodes, get<1>(e) + 1);
		root = total_nodes - 1;
		child.assign(total_nodes, -1);
		sibling.assign(total_nodes, -1);
		weight.assign(total_nodes, -1);
		vector<vector<int>> adj(total_nodes);
		KKT_WORK_ADD(initialized_slots, 4ULL * total_nodes);
		for (const auto& e: fbt_mst)
		{
			int node, parent, cost;
			tie(node, parent, cost, ignore) = e;
			sibling[node] = child[parent];
			child[parent] = node;
			weight[node] = cost;
			adj[parent].push_back(node);
		}
#ifdef KKT_EXPERIMENT_PREFIX_LABEL_DEPTH
		lca = verifier_detail::prefix_label_depth_lca(total_nodes, adj, root);
#elif defined(KKT_EXPERIMENT_DEPTH_QUERIES)
		lca = verifier_detail::depth_lca(total_nodes, adj, root);
#else
		lca = LCA(total_nodes, adj, root);
#endif
	}

	// This functions return all the F-heavy edges of a graph taking into
	// account the weights of some spanning tree, this is precisely
	// explained on the Karger-Klein-Tarjan' 1995 paper.
	vector<unsigned char> compute_heavy_marks()
	{
		KKT_PHASE(queries);
#ifdef KKT_EXPERIMENT_COMPRESSED_QUERIES
		verifier_detail::compressed_tree_path_maxima verifier(root, child, sibling, weight);
		vector<int> ancestors(G.size());
		KKT_WORK_ADD(initialized_slots, ancestors.size());
		KKT_WORK_ADD(verifier_edge_visits, G.size());
		{
		KKT_PHASE(query_gather);
		for (size_t i = 0; i < G.size(); ++i) {
			const int from = query_from(G[i]), to = query_to(G[i]);
#ifdef KKT_EXPERIMENT_DEPTH_QUERIES
			// Original vertices are FBT leaves. Distinct endpoints have a
			// proper ancestor; retain one LCA invocation for loops as well.
			const int ancestor = ancestors[i] = lca.query_depth(from, to);
			if (from != to) {
				verifier.add_request_depth(from, ancestor);
				verifier.add_request_depth(to, ancestor);
			}
#else
			const int ancestor = ancestors[i] = lca.query(from, to);
			if (ancestor != from) verifier.add_request(from, ancestor);
			if (ancestor != to) verifier.add_request(to, ancestor);
#endif
		}
		}
		verifier.compute_answer();
		vector<unsigned char> heavy_marks(G.size(), 0);
		KKT_WORK_ADD(initialized_slots, heavy_marks.size());
		KKT_WORK_ADD(verifier_edge_visits, G.size());
		{
		KKT_PHASE(mark_scatter);
		for (size_t i = 0; i < G.size(); ++i) {
			const int from = query_from(G[i]), to = query_to(G[i]);
			// Preserve the API's unmarked self-loop result before any lookup.
			if (from == to) continue;
			const int ancestor = ancestors[i];
			int maximum = numeric_limits<int>::lowest();
#ifdef KKT_EXPERIMENT_DEPTH_QUERIES
			maximum = max(maximum, verifier.lookup_depth(from, ancestor));
			maximum = max(maximum, verifier.lookup_depth(to, ancestor));
#else
			if (ancestor != from) maximum = max(maximum, verifier.lookup(from, ancestor));
			if (ancestor != to) maximum = max(maximum, verifier.lookup(to, ancestor));
#endif
			if (maximum < query_cost(G[i])) heavy_marks[i] = 1;
		}
		}
		return heavy_marks;
#else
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
				const int from = query_from(G[i]), to = query_to(G[i]);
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
				const int from = query_from(G[i]), to = query_to(G[i]);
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
			if (query_from(G[i]) != query_to(G[i]) && sol[i] < query_cost(G[i]))
				heavy_marks[i] = 1;
		}
		return heavy_marks;
#endif
	}
};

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

template <typename QueryEdge>
vector<unsigned char>
	verify_tree_marks(const vector<QueryEdge>& graph,
					  const vector<tuple<int, int, int, int>>& spanning_tree,
					  const int n)
{
	KKT_PHASE(tree_setup);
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
		auto verifier = test_graph<QueryEdge>(graph, spanning_tree, n);
		return verifier.compute_heavy_marks();
	}

	// Build flat CSR adjacency of the spanning tree in O(n).
	vector<int> head(static_cast<size_t>(n) + 1, 0);
	KKT_WORK_ADD(initialized_slots, head.size());
	KKT_WORK_ADD(verifier_edge_visits, spanning_tree.size());
	for (const auto& e : spanning_tree) {
		++head[static_cast<size_t>(get<0>(e)) + 1];
		++head[static_cast<size_t>(get<1>(e)) + 1];
	}
	for (int i = 1; i <= n; ++i) head[static_cast<size_t>(i)] += head[static_cast<size_t>(i - 1)];
	vector<int> cursor = head;
	const size_t two_tree_edges = 2ULL * spanning_tree.size();
	vector<int> adj_to(two_tree_edges);
	vector<int> adj_w(two_tree_edges);
	KKT_WORK_ADD(initialized_slots, cursor.size() + 2ULL * two_tree_edges);
	KKT_WORK_ADD(verifier_edge_visits, spanning_tree.size());
	for (const auto& e : spanning_tree) {
		const int u = get<0>(e), v = get<1>(e), w = get<2>(e);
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
	vector<QueryEdge> unresolved;
	vector<size_t> unresolved_pos;
	KKT_WORK_ADD(initialized_slots, m);
	KKT_WORK_ADD(verifier_edge_visits, m);

	{
	KKT_PHASE(queries);
	constexpr size_t kPrefetchDist = 16;
	for (size_t i = 0; i < m; ++i) {
		if (i + kPrefetchDist < m) {
			__builtin_prefetch(&info[static_cast<size_t>(query_from(graph[i + kPrefetchDist]))]);
			__builtin_prefetch(&info[static_cast<size_t>(query_to(graph[i + kPrefetchDist]))]);
		}
		const int u = query_from(graph[i]);
		const int v = query_to(graph[i]);
		if (u == v) continue;
		const int w = query_cost(graph[i]);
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
			unresolved.push_back(graph[i]);
			unresolved_pos.push_back(i);
			KKT_WORK_ADD(edge_materializations, 1);
		}
	}
	}

	if (!unresolved.empty()) {
		auto verifier = test_graph<QueryEdge>(unresolved, spanning_tree, n);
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

namespace {

template <typename QueryEdge>
vector<unsigned char>
	heavy_edge_marks_impl(const vector<QueryEdge>& graph,
									 const vector<tuple<int, int, int, int>>& general_graph,
									 const int n)
{
	KKT_PHASE(partition);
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
	// into several trees and perform the verification in each one of them.
	int next_id = 0;
	vector<int> connected_component_id(n, -1);

	vector<vector<int>> gg_adj_list(n);
	KKT_WORK_ADD(initialized_slots, 2ULL * n);
	KKT_WORK_ADD(verifier_edge_visits, general_graph.size());
	for (const auto& edg: general_graph)
	{
		int from, to;
		tie(from, to, ignore, ignore) = edg;
		gg_adj_list[from].push_back(to);
		gg_adj_list[to].push_back(from);
	}

	// Iterative DFS for connected components (avoids std::function overhead)
	vector<pair<int, size_t>> dfs_stack;  // (node, neighbor_index)

	KKT_WORK_ADD(verifier_vertex_visits, n);
	for (int start = 0; start < n; ++start)
	{
		if (connected_component_id[start] != -1) continue;

		connected_component_id[start] = next_id++;
		dfs_stack.emplace_back(start, 0);

		while (!dfs_stack.empty())
		{
			auto& [node, idx] = dfs_stack.back();
			const auto& neighbors = gg_adj_list[node];

			// Find next unvisited neighbor
			while (idx < neighbors.size() && connected_component_id[neighbors[idx]] != -1)
			{
				KKT_WORK_ADD(verifier_arc_visits, 1);
				++idx;
			}

			if (idx < neighbors.size())
			{
				KKT_WORK_ADD(verifier_arc_visits, 1);
				int next = neighbors[idx];
				++idx;
				connected_component_id[next] = connected_component_id[node];
				dfs_stack.emplace_back(next, 0);
			}
			else
			{
				dfs_stack.pop_back();
			}
		}
	}

	vector<int> next_id_by_component(next_id, 0);
	vector<vector<tuple<int, int, int, int>>> spanning_tree(next_id);
	vector<vector<tuple<int, int, int, int>>> subgraph(next_id);
	vector<int> node_mapping(n);
	KKT_WORK_ADD(initialized_slots, 3ULL * next_id + n);
	KKT_WORK_ADD(verifier_components, next_id);

	KKT_WORK_ADD(verifier_vertex_visits, n);
	for (int i = 0; i < n; ++i)
	{
		int new_id = next_id_by_component[connected_component_id[i]]++;
		node_mapping[i] = new_id;
	}

	KKT_WORK_ADD(verifier_edge_visits, general_graph.size());
	for (const auto& edg: general_graph)
	{
		int from, to, cost, id;
		tie(from, to, cost, id) = edg;

		if (connected_component_id[from] == connected_component_id[to])
		{
			spanning_tree[connected_component_id[from]].emplace_back(
				node_mapping[from], node_mapping[to], cost, id);
			KKT_WORK_ADD(edge_materializations, 1);
		}
	}

	KKT_WORK_ADD(verifier_edge_visits, graph.size());
	for (size_t position = 0; position < graph.size(); ++position)
	{
		const int from = query_from(graph[position]);
		const int to = query_to(graph[position]);
		const int cost = query_cost(graph[position]);

		if (connected_component_id[from] == connected_component_id[to])
		{
			// Component queries carry their parent graph position in the ID
			// slot. The tree verifier only reads endpoints/weights when
			// classifying an edge; the caller's original IDs remain in graph.
			subgraph[connected_component_id[from]].emplace_back(
				node_mapping[from], node_mapping[to], cost, static_cast<int>(position));
			KKT_WORK_ADD(edge_materializations, 1);
		}
	}

	vector<unsigned char> heavy_marks(graph.size(), 0);
	KKT_WORK_ADD(initialized_slots, heavy_marks.size());

	KKT_WORK_ADD(verifier_vertex_visits, next_id);
	for (int i = 0; i < next_id; ++i)
	{
		if (subgraph[i].empty() || spanning_tree[i].empty()) continue;
		const auto component_marks =
			verify_tree_marks(subgraph[i], spanning_tree[i], next_id_by_component[i]);
		KKT_WORK_ADD(verifier_edge_visits, component_marks.size());
		for (size_t j = 0; j < component_marks.size(); ++j) {
			if (component_marks[j]) heavy_marks[get<3>(subgraph[i][j])] = 1;
		}
	}

	return heavy_marks;
}

}  // namespace

vector<unsigned char> verifier_detail::heavy_edge_marks(
	const vector<tuple<int, int, int, int>>& graph,
	const vector<tuple<int, int, int, int>>& forest, const int n)
{
	return heavy_edge_marks_impl(graph, forest, n);
}

vector<unsigned char> verifier_detail::heavy_edge_marks(
	const vector<Edge>& graph,
	const vector<tuple<int, int, int, int>>& forest, const int n)
{
	return heavy_edge_marks_impl(graph, forest, n);
}

unordered_set<int>
	verify_general_graph(const vector<tuple<int, int, int, int>>& graph,
						 const vector<tuple<int, int, int, int>>& general_graph,
						 const int n)
{
	return heavy_edge_ids(graph, verifier_detail::heavy_edge_marks(graph, general_graph, n));
}

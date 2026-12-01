load("@rules_cc//cc:defs.bzl", "cc_test")

cc_test(
    name = "contraction_test",
    srcs = ["test/contraction_test.cpp"],
    copts = ["-std=c++17"],
    deps = ["//kkt:kkt_work_stats"],
)

cc_test(
    name = "complexity_test",
    srcs = ["test/complexity_test.cpp"],
    copts = ["-std=c++17"],
    deps = [
        "@gtest//:gtest_main",
        "//benchmark:fixtures",
        "//benchmark:work_metrics",
        "//kkt:kkt_work_stats",
        "//kruskal:kruskal",
    ],
)

cc_test(
    name = "filter_kkt_test",
    srcs = ["test/filter_kkt_test.cpp"],
    copts = ["-std=c++17"],
    deps = [
        "//benchmark:fixtures",
        "//filter_kkt:filter_kkt",
        "//kruskal:kruskal",
    ],
)

cc_test(
    name = "regression_test",
    srcs = ["test/regression_test.cpp"],
    copts = ["-std=c++17"],
    deps = [
        "//kkt:kkt",
        "//kruskal:kruskal",
        "//lca:lca",
        "//verifier:verifier_v2",
    ],
)

cc_test(
    name = "verifier_test",
    srcs = ["test/verifier_test.cpp"],
    deps = [
        "@gtest//:gtest_main",
        "//kruskal:kruskal",
        "//boruvka:boruvka",
        "//prim:prim",
        "//graph_utils:graph_utils",
        "//verifier:verifier",
    ],
    visibility = ["//visibility:public"],
)

cc_test(
    name = "verifier_v2_test",
    srcs = ["test/verifier_v2_test.cpp"],
    deps = [
        "@gtest//:gtest_main",
        "//kruskal:kruskal",
        "//boruvka:boruvka",
        "//prim:prim",
        "//graph_utils:graph_utils",
        "//verifier:verifier_v2",
    ],
    visibility = ["//visibility:public"],
)

cc_test(
    name = "mst_test",
    srcs = ["test/mst_test.cpp"],
    deps = [
        "@gtest//:gtest_main", 
        "//boruvka:boruvka",
        "//kruskal:kruskal",
        "//prim:prim",
        "//graph_utils:graph_utils",
    ],
    visibility = ["//visibility:public"],
)

cc_test(
    name = "kkt_test",
    srcs = ["test/kkt_test.cpp"],
    deps = [
        "@gtest//:gtest_main",
        "//kruskal:kruskal",
        "//prim:prim",
        "//boruvka:boruvka",
        "//graph_utils:graph_utils",
        "//kkt:kkt",
    ],
    visibility = ["//visibility:public"],
)

cc_test(
    name = "weight_rank_test",
    srcs = ["test/weight_rank_test.cpp"],
    copts = ["-std=c++17"],
    deps = ["//kkt:kkt"],
)

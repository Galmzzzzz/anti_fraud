# import joblib

# model = joblib.load("fraud_model.pkl")

# print("TYPE:", type(model))
# print("PARAMETERS:", model.get_params())
# print("CLASSES:", model.classes_)
# print("FEATURES:", model.feature_names_in_)
# print("TREES:", len(model.estimators_))
# print("IMPORTANCE:", model.feature_importances_)




import joblib
import numpy as np

model = joblib.load("fraud_model.pkl")

print("=== MODEL INFO ===")
print("Trees:", len(model.estimators_))
print("Features:", model.n_features_in_)
print("Classes:", model.classes_)

print("\n=== TRAINING INFO ===")
print("Samples:", model.estimators_[0].tree_.n_node_samples[0])
print("Max tree depth:", max(
    tree.tree_.max_depth for tree in model.estimators_
))

print("\n=== TREE INFO ===")
tree = model.estimators_[0].tree_

print("Nodes:", tree.node_count)
print("Leaves:", tree.n_leaves)
print("Depth:", tree.max_depth)

print("\n=== FEATURE IMPORTANCE ===")
for name, importance in zip(
    model.feature_names_in_,
    model.feature_importances_
):
    print(f"{name}: {importance:.4f}")

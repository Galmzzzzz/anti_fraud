
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


# ==========================================
# 1. Загрузка датасета
# ==========================================

df = pd.read_csv("transactions.csv")

print("Dataset shape:", df.shape)
print(df.head())


# ==========================================
# 2. Подготовка признаков
# ==========================================

# Признаки, по которым модель будет определять мошенничество
features = [
    "amount",
    "device_new",
    "ip_changed",
    "hour",
    "country"
]

# Целевая переменная:
# 0 — обычная транзакция
# 1 — мошенническая транзакция
X = df[features]
y = df["is_fraud"]


# ==========================================
# 3. One-Hot Encoding
# ==========================================

# Преобразуем категориальный признак country
# в отдельные числовые колонки

X = pd.get_dummies(
    X,
    columns=["country"],
    dtype=int
)

# Фиксируем порядок и названия признаков,
# которые ожидает модель
expected_features = [
    "amount",
    "device_new",
    "ip_changed",
    "hour",
    "country_CN",
    "country_GB",
    "country_KZ",
    "country_RU",
    "country_US"
]

X = X.reindex(columns=expected_features, fill_value=0)

print("\nFeatures:")
print(X.head())


# ==========================================
# 4. Разделение данных
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# ==========================================
# 5. Создание модели
# ==========================================

model = RandomForestClassifier(
    n_estimators=100,
    criterion="gini",
    max_depth=None,
    max_features="sqrt",
    bootstrap=True,
    random_state=42
)


# ==========================================
# 6. Обучение модели
# ==========================================

model.fit(X_train, y_train)


# ==========================================
# 7. Проверка качества
# ==========================================

y_pred = model.predict(X_test)

print("\nAccuracy:", accuracy_score(y_test, y_pred))

print("\nClassification report:")
print(classification_report(y_test, y_pred))

print("\nConfusion matrix:")
print(confusion_matrix(y_test, y_pred))


# ==========================================
# 8. Важность признаков
# ==========================================

importance = pd.DataFrame({
    "feature": X.columns,
    "importance": model.feature_importances_
})

importance = importance.sort_values(
    by="importance",
    ascending=False
)

print("\nFeature importance:")
print(importance)


# ==========================================
# 9. Сохранение обученной модели
# ==========================================

joblib.dump(model, "fraud_model.pkl")

print("\nModel saved successfully!")

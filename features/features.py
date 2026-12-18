from datetime import timedelta

from feast import Entity, FeatureView, Field, FileSource, FeatureService
from feast.types import Float64, Int64, String
from feast.value_type import ValueType

request = Entity(
    name="request_id",
    value_type=ValueType.INT64,
    join_keys=["request_id"],
    description="Identifiant unique d'une transaction",
)

transaction_source = FileSource(
    name="transaction_features_source",
    path="../data/processed/features.parquet",
    timestamp_field="event_timestamp",
)

request_features = FeatureView(
    name="request_features",
    entities=[request],
    ttl=timedelta(days=365),
    schema=[
        Field(name="transaction_amount_usd", dtype=Float64),
        Field(name="fee_amount_usd", dtype=Float64),
        Field(name="sender_age", dtype=Float64),
        Field(name="hour_of_day", dtype=Float64),
        Field(name="day_of_week", dtype=Float64),
        Field(name="days_since_last_txn", dtype=Float64),
        Field(name="account_age_days", dtype=Float64),
        Field(name="txn_count_30d", dtype=Float64),
        Field(name="language", dtype=String),
        Field(name="instrument", dtype=String),
    ],
    source=transaction_source,
    online=True,
    tags={"team": "mlops", "version": "1"},
)

scoring_v1 = FeatureService(
    name="scoring_v1",
    features=[request_features],
    tags={"team": "mlops", "version": "1"},
)

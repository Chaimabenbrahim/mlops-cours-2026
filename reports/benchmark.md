# Benchmark de latence — fraud-detection-20k, modèle v8

1000 appels par backend, après 10 appels de chauffe · Intel64 Family 6 Model 142 Stepping 12, GenuineIntel · Python 3.12.15

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|
| sklearn_pipeline | 6.699 | 10.476 | 13.989 |
| onnx_python | 0.120 | 0.239 | 0.481 |
| onnx_batch_100 | 0.582 | 0.884 | 1.252 |

Accélération ONNX vs scikit-learn (P50, 1 ligne) : x55.9

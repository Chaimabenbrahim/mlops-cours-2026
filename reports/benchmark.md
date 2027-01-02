# Benchmark de latence — fraud-detection-20k, modèle v8

1000 appels par backend, après 10 appels de chauffe · Intel64 Family 6 Model 140 Stepping 1, GenuineIntel · Python 3.12.16

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|
| sklearn_pipeline | 8.931 | 10.519 | 11.668 |
| onnx_python | 0.111 | 0.153 | 0.676 |
| onnx_batch_100 | 0.551 | 1.290 | 3.266 |

Accélération ONNX vs scikit-learn (P50, 1 ligne) : x80.3

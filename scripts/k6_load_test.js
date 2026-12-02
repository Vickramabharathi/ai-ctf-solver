import http from "k6/http";
import { check, sleep } from "k6";

// Run staged load tests:
//   k6 run -e BASE_URL=http://localhost:8000 scripts/k6_load_test.js
export const options = {
  stages: [
    { duration: "20s", target: 50 },
    { duration: "20s", target: 100 },
    { duration: "20s", target: 250 },
    { duration: "20s", target: 500 },
    { duration: "20s", target: 1000 },
    { duration: "15s", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.05"],
    http_req_duration: ["p(95)<500"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

export default function () {
  const health = http.get(`${BASE_URL}/health`);
  check(health, { "health 200": (r) => r.status === 200 });

  const metrics = http.get(`${BASE_URL}/metrics`);
  check(metrics, { "metrics 200": (r) => r.status === 200 });

  sleep(0.5);
}

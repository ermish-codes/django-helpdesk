import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  vus: 5,              // 5 virtual users (simulated concurrent users)
  duration: '60s',     // Run for 60 seconds (assignment requirement)
  thresholds: {
    http_req_duration: ['p(95)<500'],  // p95 latency < 500ms
    http_req_failed: ['rate<0.01'],    // <1% unexpected failures
  },
};

const BASE_URL = 'http://localhost:8000';

export default function () {
  // Scenario: Customer opens homepage + submits a ticket
  let res1 = http.get(BASE_URL + '/');
  check(res1, {
    'homepage status is 200': (r) => r.status === 200,
    'homepage p95 < 500ms': (r) => r.timings.duration < 500,
  });

  sleep(1);

  // Ticket list page (read-heavy operation)
  let res2 = http.get(BASE_URL + '/tickets/');
  check(res2, {
    'ticket list status is 200 or 302': (r) => r.status === 200 || r.status === 302,
  });

  sleep(1);

  // Login page (most hit page)
  let res3 = http.get(BASE_URL + '/login/');
  check(res3, {
    'login page status is 200': (r) => r.status === 200,
  });

  sleep(2);
}

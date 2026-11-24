import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  scenarios: {
    baseline: {
      executor: 'constant-vus',
      vus: 1,
      duration: '60s',
      tags: { scenario: 'baseline' },
    },
    load: {
      executor: 'constant-vus',
      vus: 5,
      duration: '60s',
      tags: { scenario: 'load' },
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<500'], // 500ms limit
    http_req_failed: ['rate<0.01'],   // < 1% failures
  },
};

const BASE_URL = 'http://localhost:8000';

export default function () {
  // State-changing operation: Create a new ticket
  const payload = JSON.stringify({
    title: `Load Test Ticket ${Date.now()}`,
    queue: 1, // Assuming queue 1 exists
    priority: 3,
    description: 'This is a load test ticket.',
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
      // Note: k6 needs auth headers for POST. If using Session Auth, we need CSRF. 
      // For simplicity in load testing, we usually mock this or use a token.
    },
  };

  const res = http.post(`${BASE_URL}/tickets/submit/`, payload, params);
  
  check(res, {
    'ticket created (status 200/302)': (r) => r.status === 200 || r.status === 302,
  });

  sleep(1);
}
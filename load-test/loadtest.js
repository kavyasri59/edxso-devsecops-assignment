
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
    vus: 50,
    duration: '1m',
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

export default function () {
    // Test Home API
    let home = http.get(`${BASE_URL}/`);

    check(home, {
        'Home API status is 200': (r) => r.status === 200,
    });

    // Test Credits API
    let credits = http.get(`${BASE_URL}/api/credits`);

    check(credits, {
        'Credits API status is 200': (r) => r.status === 200,
    });

    sleep(1);
}

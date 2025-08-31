# Test Suite

This directory contains comprehensive tests for the Purple Merit system, ensuring all acceptance criteria are met.

## Test Categories

### Unit Tests
- [API Endpoints](./unit/api-endpoints.test.js)
- [ML Model](./unit/ml-model.test.js)
- [Redis TTL](./unit/redis-ttl.test.js)
- [Engagement Tracking](./unit/engagement.test.js)

### Integration Tests
- [End-to-End Workflows](./integration/workflows.test.js)
- [Database Integration](./integration/database.test.js)
- [External Services](./integration/external-services.test.js)

### Performance Tests
- [Latency Benchmarks](./performance/latency.test.js)
- [Load Testing](./performance/load.test.js)
- [Memory Usage](./performance/memory.test.js)
- [ML Model Performance](./performance/ml-performance.test.js)

### Acceptance Tests
- [F1 Score Validation](./acceptance/f1-score.test.js)
- [CTR Improvement](./acceptance/ctr-improvement.test.js)
- [System Latency](./acceptance/system-latency.test.js)
- [TTL Semantics](./acceptance/ttl-semantics.test.js)

## Acceptance Criteria Tests

### 1. Triage Model F1 > 0.95
```javascript
describe('Triage Model F1 Score', () => {
  it('should achieve F1 score > 0.95', async () => {
    const f1Score = await calculateF1Score(testDataset);
    expect(f1Score).toBeGreaterThan(0.95);
  });
});
```

### 2. Engagement Uplift 25% CTR
```javascript
describe('CTR Improvement', () => {
  it('should achieve 25% CTR improvement', async () => {
    const ctrImprovement = await calculateCTRImprovement();
    expect(ctrImprovement).toBeGreaterThanOrEqual(25);
  });
});
```

### 3. System Latency < 50ms
```javascript
describe('JSON-RPC Latency', () => {
  it('should respond within 50ms', async () => {
    const startTime = Date.now();
    await apiClient.triageRequest(testData);
    const latency = Date.now() - startTime;
    expect(latency).toBeLessThan(50);
  });
});
```

### 4. Memory TTL Semantics
```javascript
describe('Redis TTL Semantics', () => {
  it('should correctly implement TTL semantics', async () => {
    const key = 'test-key';
    const ttl = 3600; // 1 hour
    
    await redis.setex(key, ttl, 'test-value');
    const remainingTTL = await redis.ttl(key);
    
    expect(remainingTTL).toBeLessThanOrEqual(ttl);
    expect(remainingTTL).toBeGreaterThan(0);
  });
});
```

## Test Configuration

### Environment Setup
```javascript
// jest.config.js
module.exports = {
  testEnvironment: 'node',
  setupFilesAfterEnv: ['<rootDir>/tests/setup.js'],
  testMatch: [
    '<rootDir>/tests/**/*.test.js'
  ],
  collectCoverageFrom: [
    'src/**/*.js',
    '!src/**/*.test.js'
  ],
  coverageThreshold: {
    global: {
      branches: 90,
      functions: 90,
      lines: 90,
      statements: 90
    }
  }
};
```

### Performance Test Configuration
```javascript
// performance.config.js
module.exports = {
  latency: {
    threshold: 50, // ms
    samples: 1000,
    percentile: 95
  },
  f1Score: {
    threshold: 0.95,
    testDataset: 'test-data/ml-dataset.json'
  },
  ctrImprovement: {
    threshold: 25, // percentage
    baseline: 'baseline-ctr.json',
    current: 'current-ctr.json'
  }
};
```

## Running Tests

### All Tests
```bash
npm test
```

### Unit Tests Only
```bash
npm run test:unit
```

### Integration Tests
```bash
npm run test:integration
```

### Performance Tests
```bash
npm run test:performance
```

### Acceptance Tests
```bash
npm run test:acceptance
```

### Coverage Report
```bash
npm run test:coverage
```

## Test Data

### ML Test Dataset
- Synthetic data for F1 score validation
- Edge cases for model robustness
- Performance benchmarks

### Engagement Test Data
- User interaction scenarios
- CTR calculation test cases
- A/B testing data

### Performance Test Data
- Load testing scenarios
- Latency benchmark data
- Memory usage patterns

## Continuous Integration

### GitHub Actions
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-node@v2
      - run: npm install
      - run: npm test
      - run: npm run test:performance
      - run: npm run test:acceptance
```

### Quality Gates
- All tests must pass
- Coverage must be > 90%
- Performance benchmarks must be met
- Acceptance criteria must be validated

## Monitoring Test Results

### Metrics Dashboard
- Test execution time
- Pass/fail rates
- Performance trends
- Coverage trends

### Alerting
- Test failures
- Performance regressions
- Coverage drops
- Acceptance criteria violations

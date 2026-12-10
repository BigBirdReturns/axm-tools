'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const M = require('./model.js');

test('baseline reconciles borrower, servicer, bank and investor money', () => {
  const d = M.calculate(M.createBase());
  const t = d.totals;
  assert.equal(t.borrowerReceivedCents, 6160000);
  assert.equal(t.appliedPrincipalCents, 6000000);
  assert.equal(t.appliedInterestCents, 100000);
  assert.equal(t.suspenseCents, 60000);
  assert.equal(t.servicingFeesCents, 13000);
  assert.equal(t.fundRemittedCents, 6087000);
  assert.deepEqual(d.events.filter(e => e.type === 'fund_expense').map(e => e.amountCents), [60000, 70000, 50000]);
  assert.equal(t.profitCents, 1407000);
  assert.equal(t.distributionCents, 1500000);
  assert.equal(t.distributionProfitCents, 1407000);
  assert.equal(t.distributionCapitalCents, 93000);
  assert.equal(t.bankClosingCashCents, 6907000);
  assert.equal(t.endingEquityCents, 23907000);
  assert.equal(t.reserveCents + t.unreservedCashCents, t.bankClosingCashCents);
  assert.equal(d.loans.find(l => l.id === 'DEMO-B').fundRemittedCents, 0);
  assert.equal(d.loans.find(l => l.id === 'DEMO-C').closingCostCents, 0);
  assert.ok(d.reconciliation.checks.every(c => c.ok));
});

test('returned payment reverses gross interest, its fee and net cash exactly once', () => {
  const base = M.createBase();
  const once = M.applyReturnedPayment(base);
  const twice = M.applyReturnedPayment(once);
  assert.equal(base.events.length + 1, once.events.length);
  assert.equal(twice.events.length, once.events.length);
  assert.equal(twice.sources.length, once.sources.length);
  assert.deepEqual(M.calculate(once).totals, M.calculate(twice).totals);
  const t = M.calculate(once).totals;
  assert.equal(t.profitCents, 1360000);
  assert.equal(t.bankClosingCashCents, 6860000);
  assert.equal(t.endingEquityCents, 23860000);
  assert.equal(t.distributionCapitalCents, 140000);
  assert.equal(t.servicingFeesCents, 10000);
  assert.equal(M.calculate(base).totals.profitCents, 1407000);
});

test('v1 retains its original evidence and totals after later correction and publication', () => {
  const base = M.createBase();
  const original = M.calculate(base);
  let state = M.applyReturnedPayment(base);
  state = M.publishSnapshot(state);
  assert.equal(state.snapshots.length, 2);
  assert.equal(state.selectedSnapshotId, 'nov-2026-v2');
  const historical = M.calculate(M.selectSnapshot(state, 'nov-2026-v1'));
  assert.deepEqual(historical.totals, original.totals);
  assert.deepEqual(historical.events, original.events);
  assert.equal(historical.events.some(e => e.type === 'returned_payment'), false);
  assert.equal(M.publishSnapshot(state).snapshots.length, 2);
});

test('unexplained bank shortfall blocks publication and creates no fictitious asset', () => {
  let state = M.setBankShortfall(M.applyReturnedPayment(M.createBase()), true);
  const d = M.calculate(state);
  assert.equal(d.reconciliation.gapCents, 25000);
  assert.equal(d.reconciliation.canPublish, false);
  assert.equal(d.totals.bankClosingCashCents, 6835000);
  assert.equal(d.totals.reconciledEquityCents, null);
  assert.equal(d.totals.endingEquityCents - d.totals.bankBasedAssetsCents, 25000);
  assert.equal(d.view.knowledgeThrough, '2026-12-10T20:00:00Z');
  assert.throws(() => M.publishSnapshot(state), /difference/);
  // Historical statement remains the historical statement during a current mismatch.
  assert.equal(M.calculate(M.selectSnapshot(state, 'nov-2026-v1')).reconciliation.gapCents, 0);
  // Publishing while viewing v1 must still inspect the current draft.
  assert.throws(() => M.publishSnapshot(M.selectSnapshot(state, 'nov-2026-v1')), /difference/);
  state = M.setBankShortfall(state, false);
  assert.equal(M.calculate(state).reconciliation.canPublish, true);
  assert.equal(M.publishSnapshot(state).snapshots.length, 2);
});

test('bank comparison uses independent bank evidence rather than the cash calculation', () => {
  const state = M.selectSnapshot(M.createBase(), null);
  const changedPayment = state.events.find(e => e.id === 'event-a-interest');
  changedPayment.amountCents += 10000;
  changedPayment.interestCents += 10000;
  changedPayment.remittedCents += 10000;
  const d = M.calculate(state);
  assert.equal(d.totals.expectedClosingCashCents, 6917000);
  assert.equal(d.totals.bankClosingCashCents, 6907000);
  assert.equal(d.reconciliation.gapCents, 10000);
  assert.equal(d.reconciliation.canPublish, false);
  assert.equal(d.totals.reconciledEquityCents, null);
  assert.throws(() => M.publishSnapshot(state), /difference/);
});

test('both baseline and corrected investor allocations conserve capital and distributions', () => {
  for (const state of [M.createBase(), M.applyReturnedPayment(M.createBase())]) {
    const d = M.calculate(state);
    const sum = key => d.byInvestor.reduce((a, i) => a + i[key], 0);
    assert.equal(sum('profitCents'), d.totals.profitCents);
    assert.equal(sum('distributionCents'), d.totals.distributionCents);
    assert.equal(sum('endingCapitalCents'), d.totals.endingEquityCents);
    for (const i of d.byInvestor) {
      assert.equal(i.distributionProfitCents + i.distributionCapitalCents, i.distributionCents);
      assert.equal(i.openingCapitalCents + i.profitCents - i.distributionCents, i.endingCapitalCents);
    }
  }
  const c = M.calculate(M.applyReturnedPayment(M.createBase()));
  assert.deepEqual(c.byInvestor.map(i => i.endingCapitalCents), [14316000, 9544000]);
});

test('export imports replayable inputs and recomputes results across all supported views', () => {
  const base = M.createBase();
  const corrected = M.applyReturnedPayment(base);
  const issued = M.publishSnapshot(corrected);
  const states = [base, corrected, issued, M.selectSnapshot(issued, 'nov-2026-v1'), M.setBankShortfall(issued, true)];
  for (const state of states) {
    const text = M.exportBundle(state);
    assert.equal(Object.hasOwn(JSON.parse(text), 'totals'), false);
    const restored = M.importBundle(text);
    assert.deepEqual(M.calculate(restored).totals, M.calculate(state).totals);
    assert.deepEqual(restored.snapshots, state.snapshots);
  }
});

test('import rejects unsupported fields, types, amounts, dates and prototype payloads', () => {
  const good = JSON.parse(M.exportBundle(M.createBase()));
  for (const patch of [
    { synthetic: false }, { schema_version: '1' }, { fixture_id: 'real-fund' },
    { totals: { profitCents: 999999999 } }, { bankShortfallCents: 1 },
    { bankShortfallCents: 9007199254740992 }, { bankShortfallCents: '25000' },
    { correctionEvents: ['event-return-a', 'event-return-a'] },
    { correctionEvents: [{ id: 'event-return-a' }] },
    { selectedSnapshotId: 'missing' }, { snapshots: [] }
  ]) assert.throws(() => M.importBundle(JSON.stringify({ ...good, ...patch })));
  assert.throws(() => M.importBundle(JSON.stringify(good).replace('"schema_version":1', '"__proto__":{"polluted":true},"schema_version":1')));
  assert.equal({}.polluted, undefined);
  assert.throws(() => M.importBundle('x'.repeat(150001)), /150 KB/);
  assert.throws(() => M.importBundle('{'));
  const changedV1 = structuredClone(good);
  changedV1.snapshots[0].publishedAt = '2026-12-02T17:00:00Z';
  assert.throws(() => M.importBundle(JSON.stringify(changedV1)), /preserved/);
  const futureHistory = JSON.parse(M.exportBundle(M.publishSnapshot(M.applyReturnedPayment(M.createBase()))));
  futureHistory.snapshots[1].publishedAt = '2026-12-01T17:00:00Z';
  assert.throws(() => M.importBundle(JSON.stringify(futureHistory)), /predates/);
  futureHistory.snapshots[1].publishedAt = '2027-02-30T17:00:00Z';
  assert.throws(() => M.importBundle(JSON.stringify(futureHistory)), /date/);
});

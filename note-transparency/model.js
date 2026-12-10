(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.NoteModel = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  // A deliberately bounded synthetic model, not a generic servicing/accounting engine.
  // Money uses integer US cents. Historical statements replay the events known then.
  const FIXTURE = 'note-evidence-three-loan-v1';
  const PERIOD = { id: '2026-11', start: '2026-11-01', end: '2026-11-30' };
  const RETURN_ID = 'event-return-a';
  const MAX_BYTES = 150000;
  const MAX_SNAPSHOTS = 30;
  const clone = value => JSON.parse(JSON.stringify(value));
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
  const fail = message => { throw new Error(message); };

  const POLICIES = {
    accountingBasis: 'Synthetic cash/at-cost illustration; not GAAP, tax reporting or a fair-value NAV.',
    loanCost: 'Purchase cost includes acquisition costs. No discount accretion or interim valuation changes.',
    gain: 'Loan C fully pays off; realized discount gain equals its principal receipt less its purchase cost.',
    distribution: 'Illustrative profit-first distribution, then return of capital; actual documents must replace this policy.',
    allocation: 'Two synthetic equity investors share every amount 60% / 40%; no preference, hurdle, catch-up or side letter.',
    suspense: 'Loan B partial payment stays with the servicer as borrower suspense; excluded from fund cash and earnings.',
    reserve: 'Designated cash reserve remains in the bank; the designation is not an expense.',
    corrections: 'Append attributable corrections; retain each locally issued statement and its event set.',
    authorization: 'View simulation only. This static demo provides no authentication, authorization, custody or money movement.',
    importScope: 'Imports replay this fixed synthetic fixture and its allowlisted correction. They do not accept real loan data.'
  };
  const LOANS = [
    { id: 'DEMO-A', label: 'Current income note', status: 'Current', openingPrincipalCents: 10000000, purchaseCostCents: 8000000, annualCouponBps: 600, interestOnly: true, lien: 'First', geography: 'Synthetic asset A' },
    { id: 'DEMO-B', label: 'Partial payment note', status: 'Partial / unapplied', openingPrincipalCents: 12000000, purchaseCostCents: 9000000, annualCouponBps: null, interestOnly: false, lien: 'First', geography: 'Synthetic asset B' },
    { id: 'DEMO-C', label: 'Resolved discount note', status: 'Paid off', openingPrincipalCents: 6000000, purchaseCostCents: 4500000, annualCouponBps: null, interestOnly: false, lien: 'First', geography: 'Synthetic asset C' }
  ];
  const INVESTORS = [
    { id: 'DEMO-INV-A', label: 'Investor A', shareBps: 6000, openingCapitalCents: 14400000 },
    { id: 'DEMO-INV-B', label: 'Investor B', shareBps: 4000, openingCapitalCents: 9600000 }
  ];
  const FUND = { openingCashCents: 2500000, openingCapitalCents: 24000000, openingLoanCostCents: 21500000, reserveCents: 2000000 };
  const BASE_EVENTS = [
    { id: 'event-a-interest', type: 'loan_payment', loanId: 'DEMO-A', label: 'A: interest receipt', effectiveAt: '2026-11-05', recordedAt: '2026-12-01T08:00:00Z', sourceId: 'source-servicer-nov', amountCents: 50000, principalCents: 0, interestCents: 50000, suspenseCents: 0, servicingFeeCents: 3000, remittedCents: 47000 },
    { id: 'event-b-suspense', type: 'loan_payment', loanId: 'DEMO-B', label: 'B: partial receipt held in suspense', effectiveAt: '2026-11-12', recordedAt: '2026-12-01T08:00:00Z', sourceId: 'source-servicer-nov', amountCents: 60000, principalCents: 0, interestCents: 0, suspenseCents: 60000, servicingFeeCents: 0, remittedCents: 0 },
    { id: 'event-c-payoff', type: 'loan_payment', loanId: 'DEMO-C', label: 'C: full payoff', effectiveAt: '2026-11-20', recordedAt: '2026-12-01T08:00:00Z', sourceId: 'source-servicer-nov', amountCents: 6050000, principalCents: 6000000, interestCents: 50000, suspenseCents: 0, servicingFeeCents: 10000, remittedCents: 6040000 },
    { id: 'event-admin-cost', type: 'fund_expense', label: 'Fund administration expense', effectiveAt: '2026-11-25', recordedAt: '2026-12-01T09:00:00Z', sourceId: 'source-fund-costs', amountCents: 60000 },
    { id: 'event-legal-cost', type: 'fund_expense', label: 'Workout legal expense', effectiveAt: '2026-11-25', recordedAt: '2026-12-01T09:00:00Z', sourceId: 'source-fund-costs', amountCents: 70000 },
    { id: 'event-manager-cost', type: 'fund_expense', label: 'Manager expense', effectiveAt: '2026-11-25', recordedAt: '2026-12-01T09:00:00Z', sourceId: 'source-fund-costs', amountCents: 50000 },
    { id: 'event-distribution', type: 'distribution', label: 'Investor distribution paid', effectiveAt: '2026-11-28', recordedAt: '2026-12-01T10:00:00Z', sourceId: 'source-bank-nov', amountCents: 1500000 }
  ];
  const RETURN_EVENT = {
    id: RETURN_ID, type: 'returned_payment', loanId: 'DEMO-A', label: 'A: returned payment and servicing fee reversed',
    effectiveAt: '2026-11-29', recordedAt: '2026-12-03T10:00:00Z', sourceId: 'source-return-dec3',
    reversesEventId: 'event-a-interest', amountCents: -50000, principalCents: 0, interestCents: -50000,
    suspenseCents: 0, servicingFeeCents: -3000, remittedCents: -47000,
    reason: 'Synthetic notice received 3 December reverses November interest, the associated fee and net remittance. The already paid distribution remains unchanged.'
  };
  const BASE_SOURCE_IDS = ['source-servicer-nov', 'source-bank-nov', 'source-fund-costs', 'source-capital-register', 'source-policy-v1'];
  const RETURN_SOURCE_IDS = ['source-return-dec3', 'source-bank-correction'];
  const BASE_EVENT_IDS = BASE_EVENTS.map(e => e.id);

  function baseSources() {
    return [
      { id: BASE_SOURCE_IDS[0], label: 'November servicing statement', type: 'Servicer report', asOf: '2026-11-30', receivedAt: '2026-12-01T08:00:00Z', synthetic: true, rows: BASE_EVENTS.filter(e => e.type === 'loan_payment').map(e => ({ id: e.id, label: e.label, loanId: e.loanId, amountCents: e.amountCents, principalCents: e.principalCents, interestCents: e.interestCents, suspenseCents: e.suspenseCents, servicingFeeCents: e.servicingFeeCents, remittedCents: e.remittedCents })) },
      { id: BASE_SOURCE_IDS[1], label: 'November fund bank statement', type: 'Bank statement', asOf: '2026-11-30', receivedAt: '2026-12-01T10:00:00Z', synthetic: true, rows: [{ id: 'bank-open', label: 'Opening bank cash', amountCents: 2500000 }, { id: 'bank-a', label: 'A net remittance', amountCents: 47000 }, { id: 'bank-c', label: 'C net remittance', amountCents: 6040000 }, { id: 'bank-costs', label: 'Fund expenses paid', amountCents: -180000 }, { id: 'bank-distribution', label: 'Distribution paid', amountCents: -1500000 }, { id: 'bank-close', label: 'Closing bank cash', amountCents: 6907000 }] },
      { id: BASE_SOURCE_IDS[2], label: 'Approved fund expense register', type: 'Fund ledger', asOf: '2026-11-30', receivedAt: '2026-12-01T09:00:00Z', synthetic: true, rows: BASE_EVENTS.filter(e => e.type === 'fund_expense').map(e => ({ id: e.id, label: e.label, amountCents: e.amountCents })) },
      { id: BASE_SOURCE_IDS[3], label: 'Synthetic equity ownership register', type: 'Capital register', asOf: '2026-11-01', receivedAt: '2026-12-01T09:00:00Z', synthetic: true, rows: INVESTORS.map(i => ({ id: i.id, label: i.label, amountCents: i.openingCapitalCents, shareBps: i.shareBps })) },
      { id: BASE_SOURCE_IDS[4], label: 'Illustrative distribution and accounting policy', type: 'Demo policy', asOf: '2026-11-01', receivedAt: '2026-12-01T09:00:00Z', synthetic: true, rows: [{ id: 'policy', label: 'Profit first, then returned capital; 60% / 40%; cash / at cost; reserve is a designation', amountCents: 0 }] }
    ];
  }
  function returnSources() {
    return [
      { id: RETURN_SOURCE_IDS[0], label: 'A returned payment notice', type: 'Servicer correction', asOf: '2026-11-29', receivedAt: RETURN_EVENT.recordedAt, synthetic: true, rows: [{ id: RETURN_ID, label: RETURN_EVENT.label, loanId: 'DEMO-A', amountCents: -50000, interestCents: -50000, servicingFeeCents: -3000, remittedCents: -47000 }] },
      { id: RETURN_SOURCE_IDS[1], label: 'Bank correction received 3 December', type: 'Bank correction', asOf: '2026-11-29', receivedAt: '2026-12-03T10:05:00Z', synthetic: true, rows: [{ id: 'bank-return-a', label: 'Net remittance reversed', amountCents: -47000 }, { id: 'bank-corrected-close', label: 'Corrected November bank cash', amountCents: 6860000 }] }
    ];
  }
  function baseSnapshot() {
    return { id: 'nov-2026-v1', version: 1, label: 'November · issued v1', publishedAt: '2026-12-01T17:00:00Z', asOf: PERIOD.end, eventIds: BASE_EVENT_IDS.slice(), sourceIds: BASE_SOURCE_IDS.slice() };
  }
  function createBase() {
    return { schema_version: 1, synthetic: true, fixture_id: FIXTURE, period: clone(PERIOD), policies: clone(POLICIES), fund: clone(FUND), loans: clone(LOANS), investors: clone(INVESTORS), sources: baseSources(), events: clone(BASE_EVENTS), snapshots: [baseSnapshot()], selectedSnapshotId: 'nov-2026-v1', bankShortfallCents: 0 };
  }
  function assertState(state) {
    if (!state || state.schema_version !== 1 || state.synthetic !== true || state.fixture_id !== FIXTURE) fail('Unsupported synthetic state.');
    if (!Array.isArray(state.events) || !Array.isArray(state.snapshots)) fail('Invalid event or snapshot history.');
    if (state.bankShortfallCents !== 0 && state.bankShortfallCents !== 25000) fail('Unsupported bank scenario.');
  }
  function currentHasReturn(state) { return state.events.some(e => e.id === RETURN_ID); }
  function activeSnapshot(state) {
    if (state.selectedSnapshotId === null) return null;
    const snapshot = state.snapshots.find(s => s.id === state.selectedSnapshotId);
    if (!snapshot) fail('Unknown statement version.');
    return snapshot;
  }
  function split(total) {
    const first = Math.round(total * 0.6);
    return [first, total - first];
  }
  function sum(rows, field) { return rows.reduce((total, row) => total + (row[field] || 0), 0); }
  function check(id, label, left, right) { return { id, label, ok: left === right, differenceCents: left - right }; }

  function calculate(state) {
    assertState(state);
    const snapshot = activeSnapshot(state);
    const selectedIds = snapshot ? snapshot.eventIds : state.events.map(e => e.id);
    const events = state.events.filter(e => selectedIds.includes(e.id));
    const returned = events.some(e => e.id === RETURN_ID);
    const sourceIds = snapshot ? snapshot.sourceIds : state.sources.map(s => s.id);
    const sources = state.sources.filter(s => sourceIds.includes(s.id));
    const bankShortfallCents = snapshot ? 0 : state.bankShortfallCents;
    const loans = LOANS.map(loan => {
      const txns = events.filter(e => e.loanId === loan.id);
      const principal = sum(txns, 'principalCents');
      const closed = loan.id === 'DEMO-C' && principal === loan.openingPrincipalCents;
      return {
        ...clone(loan), status: loan.id === 'DEMO-A' && returned ? 'Payment returned' : loan.status,
        borrowerReceivedCents: sum(txns, 'amountCents'), appliedPrincipalCents: principal,
        appliedInterestCents: sum(txns, 'interestCents'), suspenseCents: sum(txns, 'suspenseCents'),
        servicingFeesCents: sum(txns, 'servicingFeeCents'), fundRemittedCents: sum(txns, 'remittedCents'),
        realizedGainCents: closed ? principal - loan.purchaseCostCents : 0,
        closingPrincipalCents: loan.openingPrincipalCents - principal,
        closingCostCents: closed ? 0 : loan.purchaseCostCents,
        sourceIds: Array.from(new Set(txns.map(e => e.sourceId))), events: clone(txns)
      };
    });
    const totals = {
      openingCapitalCents: FUND.openingCapitalCents, openingLoanCostCents: FUND.openingLoanCostCents,
      openingCashCents: FUND.openingCashCents, borrowerReceivedCents: sum(loans, 'borrowerReceivedCents'),
      appliedPrincipalCents: sum(loans, 'appliedPrincipalCents'), appliedInterestCents: sum(loans, 'appliedInterestCents'),
      suspenseCents: sum(loans, 'suspenseCents'), servicingFeesCents: sum(loans, 'servicingFeesCents'),
      fundRemittedCents: sum(loans, 'fundRemittedCents'), realizedGainCents: sum(loans, 'realizedGainCents'),
      fundExpensesCents: sum(events.filter(e => e.type === 'fund_expense'), 'amountCents'),
      distributionCents: sum(events.filter(e => e.type === 'distribution'), 'amountCents'), reserveCents: FUND.reserveCents,
      residualLoanCostCents: sum(loans, 'closingCostCents'), endingPrincipalCents: sum(loans, 'closingPrincipalCents')
    };
    totals.profitCents = totals.realizedGainCents + totals.appliedInterestCents - totals.servicingFeesCents - totals.fundExpensesCents;
    totals.distributionProfitCents = Math.max(0, Math.min(totals.distributionCents, totals.profitCents));
    totals.distributionCapitalCents = totals.distributionCents - totals.distributionProfitCents;
    totals.expectedClosingCashCents = totals.openingCashCents + totals.fundRemittedCents - totals.fundExpensesCents - totals.distributionCents;
    // Bank evidence is independent of the loan-ledger calculation being checked.
    const bankSource = sources.find(s => s.id === 'source-bank-correction') || sources.find(s => s.id === 'source-bank-nov');
    const bankRow = bankSource && bankSource.rows.find(row => row.id === 'bank-corrected-close' || row.id === 'bank-close');
    if (!bankRow || !Number.isSafeInteger(bankRow.amountCents)) fail('Selected statement lacks a valid bank closing-balance record.');
    totals.bankClosingCashCents = bankRow.amountCents - bankShortfallCents;
    totals.unreservedCashCents = totals.bankClosingCashCents - totals.reserveCents;
    totals.endingEquityCents = totals.openingCapitalCents + totals.profitCents - totals.distributionCents;
    totals.bankBasedAssetsCents = totals.residualLoanCostCents + totals.bankClosingCashCents;
    const allocations = {
      profit: split(totals.profitCents), distribution: split(totals.distributionCents),
      distributedProfit: split(totals.distributionProfitCents), distributedCapital: split(totals.distributionCapitalCents)
    };
    const byInvestor = INVESTORS.map((investor, i) => ({
      ...clone(investor), profitCents: allocations.profit[i], distributionCents: allocations.distribution[i],
      distributionProfitCents: allocations.distributedProfit[i], distributionCapitalCents: allocations.distributedCapital[i],
      endingCapitalCents: investor.openingCapitalCents + allocations.profit[i] - allocations.distribution[i]
    }));
    const checks = [
      check('borrower-application', 'Borrower receipts equal applied amounts plus suspense', totals.borrowerReceivedCents, totals.appliedPrincipalCents + totals.appliedInterestCents + totals.suspenseCents),
      check('servicer-remittance', 'Applied cash equals remittances plus servicing fees', totals.appliedPrincipalCents + totals.appliedInterestCents, totals.fundRemittedCents + totals.servicingFeesCents),
      check('bank-match', 'Calculated fund cash matches the bank evidence', totals.expectedClosingCashCents, totals.bankClosingCashCents),
      check('equity-assets', 'Recorded ending equity matches remaining cost plus bank cash', totals.endingEquityCents, totals.bankBasedAssetsCents),
      check('investor-capital', 'Investor ending capital sums to recorded fund equity', sum(byInvestor, 'endingCapitalCents'), totals.endingEquityCents),
      check('investor-distribution', 'Investor distributions sum to the paid amount', sum(byInvestor, 'distributionCents'), totals.distributionCents),
      check('distribution-source', 'Distribution components sum to total cash paid', totals.distributionProfitCents + totals.distributionCapitalCents, totals.distributionCents)
    ];
    const matched = checks.every(c => c.ok);
    totals.reconciledEquityCents = matched ? totals.endingEquityCents : null;
    if (bankShortfallCents) sources.push({ id: 'source-bank-variance', label: 'Synthetic bank shortfall scenario', type: 'Scenario input', asOf: PERIOD.end, receivedAt: '2026-12-10T20:00:00Z', synthetic: true, rows: [{ id: 'bank-variant', label: 'Bank reports $250 less; explanation unresolved', amountCents: totals.bankClosingCashCents }, { id: 'unexplained-gap', label: 'Unexplained difference; no asset or receivable invented', amountCents: -bankShortfallCents }] });
    const knowledgeThrough = sources.map(s => s.receivedAt).concat(events.map(e => e.recordedAt)).sort((a, b) => Date.parse(a) - Date.parse(b)).pop();
    return {
      view: { id: snapshot ? snapshot.id : 'draft', label: snapshot ? snapshot.label : 'November · current draft', version: snapshot ? snapshot.version : null, isPublished: !!snapshot, asOf: PERIOD.end, knowledgeThrough, publishedAt: snapshot ? snapshot.publishedAt : null },
      totals, loans, byInvestor,
      reconciliation: { gapCents: totals.expectedClosingCashCents - totals.bankClosingCashCents, matched, canPublish: matched, checks, explanation: matched ? 'The synthetic loan, servicing, bank and investor amounts reconcile.' : 'An unexplained bank difference blocks local issuance. The difference is not treated as a verified receivable, loss or NAV adjustment.' },
      events: clone(events), sources: clone(sources), history: clone(state.snapshots), policies: clone(POLICIES), synthetic: true
    };
  }

  function applyReturnedPayment(state) {
    assertState(state);
    const next = clone(state);
    next.selectedSnapshotId = null;
    if (!currentHasReturn(next)) {
      next.events.push(clone(RETURN_EVENT));
      next.sources.push(...returnSources());
    }
    return next;
  }
  function setBankShortfall(state, enabled) {
    assertState(state);
    if (typeof enabled !== 'boolean') fail('Bank shortfall must be true or false.');
    const next = clone(state);
    next.selectedSnapshotId = null;
    next.bankShortfallCents = enabled ? 25000 : 0;
    return next;
  }
  function selectSnapshot(state, id) {
    assertState(state);
    if (id !== null && !state.snapshots.some(s => s.id === id)) fail('Unknown statement version.');
    const next = clone(state);
    next.selectedSnapshotId = id;
    return next;
  }
  function publishSnapshot(state) {
    assertState(state);
    const next = selectSnapshot(state, null);
    const result = calculate(next);
    if (!result.reconciliation.canPublish) fail('Resolve the unexplained bank difference before issuing a statement.');
    const ids = next.events.map(e => e.id);
    const existing = next.snapshots.find(s => JSON.stringify(s.eventIds) === JSON.stringify(ids));
    if (existing) { next.selectedSnapshotId = existing.id; return next; }
    if (next.snapshots.length >= MAX_SNAPSHOTS) fail('Synthetic statement history limit reached.');
    const version = next.snapshots.length + 1;
    const snapshot = {
      id: `nov-2026-v${version}`, version, label: `November · issued v${version}`,
      publishedAt: new Date().toISOString(), asOf: PERIOD.end, eventIds: ids,
      sourceIds: next.sources.map(s => s.id)
    };
    next.snapshots.push(snapshot);
    next.selectedSnapshotId = snapshot.id;
    return next;
  }

  function exportBundle(state) {
    assertState(state);
    // Only replayable inputs travel. No rendered totals or arbitrary loan rows are trusted.
    return JSON.stringify({
      schema_version: 1, synthetic: true, fixture_id: FIXTURE,
      correctionEvents: currentHasReturn(state) ? [RETURN_ID] : [],
      bankShortfallCents: state.bankShortfallCents,
      snapshots: state.snapshots.map(s => ({ id: s.id, version: s.version, publishedAt: s.publishedAt, correctionEvents: s.eventIds.includes(RETURN_ID) ? [RETURN_ID] : [] })),
      selectedSnapshotId: state.selectedSnapshotId
    }, null, 2);
  }
  function assertPlainObject(value, label) {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) fail(`${label} must be an object.`);
    if (Object.getPrototypeOf(value) !== Object.prototype) fail(`${label} has an invalid prototype.`);
  }
  function exactKeys(object, keys, label) {
    assertPlainObject(object, label);
    const actual = Object.keys(object);
    if (actual.length !== keys.length || actual.some(key => !keys.includes(key))) fail(`${label} contains missing or unsupported fields.`);
    for (const key of keys) if (!own(object, key)) fail(`${label} is missing ${key}.`);
  }
  function validCorrections(value, label) {
    if (!Array.isArray(value) || value.length > 1 || value.some(id => id !== RETURN_ID)) fail(`${label} contains an unsupported correction.`);
    return value.length === 1;
  }
  function validDate(value) {
    if (typeof value !== 'string' || value.length < 20 || value.length > 24 || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$/.test(value) || !Number.isFinite(Date.parse(value))) return false;
    const canonical = new Date(value).toISOString();
    return canonical === value || canonical.replace('.000Z', 'Z') === value;
  }
  function importBundle(jsonString) {
    if (typeof jsonString !== 'string' || jsonString.length > MAX_BYTES || new TextEncoder().encode(jsonString).length > MAX_BYTES) fail('Import must be a small synthetic JSON bundle (maximum 150 KB).');
    let bundle;
    try { bundle = JSON.parse(jsonString); } catch (_) { fail('Import is not valid JSON.'); }
    exactKeys(bundle, ['schema_version', 'synthetic', 'fixture_id', 'correctionEvents', 'bankShortfallCents', 'snapshots', 'selectedSnapshotId'], 'Bundle');
    if (bundle.schema_version !== 1 || bundle.synthetic !== true || bundle.fixture_id !== FIXTURE) fail('Only this fixed synthetic fixture is supported.');
    const hasReturn = validCorrections(bundle.correctionEvents, 'Bundle');
    if (!Number.isSafeInteger(bundle.bankShortfallCents) || ![0, 25000].includes(bundle.bankShortfallCents)) fail('Invalid bank scenario amount.');
    if (!Array.isArray(bundle.snapshots) || bundle.snapshots.length < 1 || bundle.snapshots.length > MAX_SNAPSHOTS) fail('Invalid statement history size.');
    // With one allowlisted correction there can be only two distinct issued input sets.
    if (bundle.snapshots.length > 2) fail('Duplicate or unsupported synthetic statement history.');
    let state = createBase();
    if (hasReturn) state = applyReturnedPayment(state);
    const snapshots = [];
    bundle.snapshots.forEach((entry, index) => {
      exactKeys(entry, ['id', 'version', 'publishedAt', 'correctionEvents'], 'Statement');
      if (entry.version !== index + 1 || entry.id !== `nov-2026-v${index + 1}` || !validDate(entry.publishedAt)) fail('Invalid statement identity or publication date.');
      const corrected = validCorrections(entry.correctionEvents, 'Statement');
      if (index === 0 && (corrected || entry.publishedAt !== baseSnapshot().publishedAt)) fail('The original issued statement must be preserved.');
      if (index > 0 && (!corrected || !hasReturn)) fail('Statement correction history is inconsistent.');
      if (corrected && Date.parse(entry.publishedAt) < Date.parse('2026-12-03T10:05:00Z')) fail('A corrected statement predates its evidence.');
      snapshots.push({ id: entry.id, version: entry.version, label: `November · issued v${entry.version}`, publishedAt: entry.publishedAt, asOf: PERIOD.end, eventIds: BASE_EVENT_IDS.concat(corrected ? [RETURN_ID] : []), sourceIds: BASE_SOURCE_IDS.concat(corrected ? RETURN_SOURCE_IDS : []) });
    });
    if (bundle.selectedSnapshotId !== null && (typeof bundle.selectedSnapshotId !== 'string' || !snapshots.some(s => s.id === bundle.selectedSnapshotId))) fail('Invalid selected statement.');
    state.snapshots = snapshots;
    state.selectedSnapshotId = bundle.selectedSnapshotId;
    state.bankShortfallCents = bundle.bankShortfallCents;
    calculate(state); // Recompute everything from the known fixture and accepted events.
    return state;
  }

  return Object.freeze({ createBase, calculate, applyReturnedPayment, setBankShortfall, publishSnapshot, selectSnapshot, exportBundle, importBundle });
});

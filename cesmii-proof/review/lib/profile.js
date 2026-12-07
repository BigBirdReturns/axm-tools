/* AXM SM Profile export: turns a line report (axm.line.report/1) into an OPC UA NodeSet2 XML SM Profile.
   Each job (role) the report worked out becomes an ObjectType that extends PackML's PackMLBaseObjectType, with
   what it takes in, what it makes and what it feeds. Each machine becomes an instance of its role, carrying the
   i3X element it came from and the evidence for its role. Plain JavaScript, no dependencies.
   Browser: window.AXM.profile.nodeset(report) -> string. Node: require('./profile.js').nodeset(report). */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') { window.AXM = window.AXM || {}; window.AXM.profile = api; }
})(this, function () {
  'use strict';

  var UA_NS = 'http://opcfoundation.org/UA/';
  var PACKML = 'http://opcfoundation.org/UA/PackML/';
  var MODEL = 'urn:axm:sm-profile:equipment-roles';
  var TYPE_NAME = { 'filler': ['FillingType', 'Filling'], 'capper': ['CappingType', 'Capping'], 'labeler': ['LabelingType', 'Labeling'],
    'case-packer': ['CasePackingType', 'Case packing'], 'palletizer': ['PalletizingType', 'Palletizing'],
    'machine': ['ProductionUnitType', 'Production unit'] };
  var TYPE_PROPS = [
    ['Takes', 'Material the machine takes in, in its measured unit.'],
    ['Produces', 'Material the machine makes, in its measured unit.'],
    ['Feeds', 'The job downstream that receives its output.']
  ];

  function esc(s) {
    return String(s === null || s === undefined ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '');
  }
  function browse(s) { return String(s || 'Unnamed').replace(/[^A-Za-z0-9_\-]/g, '_'); }
  function dateOf(report) {
    var s = report && report.source && (report.source.readAt || report.window && report.window.end);
    var d = s ? new Date(s) : null;
    return d && !isNaN(d.getTime()) ? d.toISOString().replace(/\.\d{3}Z$/, 'Z') : '2026-12-07T00:00:00Z';
  }

  function nodeset(report) {
    if (!report || !Array.isArray(report.machines)) throw new Error('The report has no machines to describe.');
    var machines = report.machines.slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
    var byId = {}; machines.forEach(function (m) { byId[m.id] = m; });
    var feeds = {}; (report.flow || []).forEach(function (f) { if (byId[f.to]) (feeds[f.from] = feeds[f.from] || []).push(byId[f.to]); });
    var when = dateOf(report);
    var out = [];
    function line(s) { out.push(s); }
    function value(type, v) { return '<Value><uax:' + type + '>' + esc(v) + '</uax:' + type + '></Value>'; }

    line('<?xml version="1.0" encoding="utf-8"?>');
    line('<UANodeSet xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd" xmlns:uax="http://opcfoundation.org/UA/2008/02/Types.xsd" LastModified="' + when + '">');
    line('  <NamespaceUris>');
    line('    <Uri>' + MODEL + '</Uri>');
    line('    <Uri>' + PACKML + '</Uri>');
    line('  </NamespaceUris>');
    line('  <Models>');
    line('    <Model ModelUri="' + MODEL + '" Version="1.0.0" PublicationDate="' + when + '">');
    line('      <RequiredModel ModelUri="' + UA_NS + '" Version="1.04.6" PublicationDate="2020-04-14T00:00:00Z" />');
    line('      <RequiredModel ModelUri="' + PACKML + '" Version="1.01" PublicationDate="2020-10-08T00:00:00Z" />');
    line('    </Model>');
    line('  </Models>');
    line('  <Aliases>');
    [['Boolean', 'i=1'], ['String', 'i=12'], ['Double', 'i=11'], ['Organizes', 'i=35'], ['HasModellingRule', 'i=37'],
      ['HasTypeDefinition', 'i=40'], ['HasSubtype', 'i=45'], ['HasProperty', 'i=46'], ['HasComponent', 'i=47']].forEach(function (a) {
      line('    <Alias Alias="' + a[0] + '">' + a[1] + '</Alias>');
    });
    line('  </Aliases>');

    // one ObjectType per job found on this line
    var roles = [];
    machines.forEach(function (m) { var r = TYPE_NAME[m.role] ? m.role : 'machine'; if (roles.indexOf(r) < 0) roles.push(r); });
    var typeIds = {}, next = 1001;
    roles.forEach(function (role) {
      var sample = machines.filter(function (m) { return (TYPE_NAME[m.role] ? m.role : 'machine') === role; })[0];
      var takes = sample.tookIn && sample.tookIn.unit || 'not measured';
      var produces = sample.made && sample.made.unit || 'not measured';
      var downs = (feeds[sample.id] || []).map(function (d) { return (TYPE_NAME[d.role] || TYPE_NAME.machine)[1]; });
      var feedsText = downs.length ? downs.join(', ') : 'end of line';
      var vals = { Takes: takes, Produces: produces, Feeds: feedsText };
      var tid = 'ns=1;i=' + next, tn = TYPE_NAME[role];
      typeIds[role] = tid;
      var propIds = TYPE_PROPS.map(function (p, k) { return 'ns=1;i=' + (next + 1 + k); });
      line('  <UAObjectType NodeId="' + tid + '" BrowseName="1:' + tn[0] + '">');
      line('    <DisplayName>' + tn[0] + '</DisplayName>');
      line('    <Description>' + esc(tn[1] + ': takes ' + takes + ', produces ' + produces + ', feeds ' + feedsText +
        '. Worked out from the machines\' own i3X records by the AXM shift report.') + '</Description>');
      line('    <References>');
      line('      <Reference ReferenceType="HasSubtype" IsForward="false">ns=2;i=6</Reference>');
      propIds.forEach(function (pid) { line('      <Reference ReferenceType="HasProperty">' + pid + '</Reference>'); });
      line('    </References>');
      line('  </UAObjectType>');
      TYPE_PROPS.forEach(function (p, k) {
        line('  <UAVariable NodeId="' + propIds[k] + '" BrowseName="1:' + p[0] + '" ParentNodeId="' + tid + '" DataType="String">');
        line('    <DisplayName>' + p[0] + '</DisplayName>');
        line('    <Description>' + esc(p[1]) + '</Description>');
        line('    <References>');
        line('      <Reference ReferenceType="HasTypeDefinition">i=68</Reference>');
        line('      <Reference ReferenceType="HasModellingRule">i=78</Reference>');
        line('      <Reference ReferenceType="HasProperty" IsForward="false">' + tid + '</Reference>');
        line('    </References>');
        line('    ' + value('String', vals[p[0]]));
        line('  </UAVariable>');
      });
      next += 10;
    });

    // the line, organizing its machines in flow order
    var lineId = 'ns=1;s=line';
    var src = report.source || {};
    line('  <UAObject NodeId="' + lineId + '" BrowseName="1:ProductionLine" ParentNodeId="i=85">');
    line('    <DisplayName>' + esc('Production line' + (src.serverName ? ' (' + src.serverName + ')' : '')) + '</DisplayName>');
    line('    <Description>' + esc('Machines in material-flow order, each typed by the job the report worked out. ' +
      (src.label || '') + ' Report window ' + (report.window ? report.window.start + ' to ' + report.window.end : '') + '.') + '</Description>');
    line('    <References>');
    line('      <Reference ReferenceType="HasTypeDefinition">i=61</Reference>');
    line('      <Reference ReferenceType="Organizes" IsForward="false">i=85</Reference>');
    machines.forEach(function (m) { line('      <Reference ReferenceType="Organizes">ns=1;s=' + esc(m.key) + '</Reference>'); });
    line('    </References>');
    line('  </UAObject>');

    machines.forEach(function (m) {
      var role = TYPE_NAME[m.role] ? m.role : 'machine';
      var nid = 'ns=1;s=' + m.key;
      var downs = (feeds[m.id] || []).map(function (d) { return d.name; });
      var props = [
        ['Takes', m.tookIn && m.tookIn.unit || 'not measured'],
        ['Produces', m.made && m.made.unit || 'not measured'],
        ['Feeds', downs.length ? downs.join(', ') : 'end of line'],
        ['SourceElementId', m.id],
        ['LineOrder', String(m.order)],
        ['RoleEvidence', (m.roleEvidence || []).map(function (e) { return e.text; }).join(' ')]
      ];
      line('  <UAObject NodeId="' + esc(nid) + '" BrowseName="1:' + esc(browse(m.name)) + '" ParentNodeId="' + lineId + '">');
      line('    <DisplayName>' + esc(m.name) + '</DisplayName>');
      line('    <Description>' + esc((m.roleName || role) + ', position ' + m.order + ' on the line.') + '</Description>');
      line('    <References>');
      line('      <Reference ReferenceType="HasTypeDefinition">' + typeIds[role] + '</Reference>');
      line('      <Reference ReferenceType="Organizes" IsForward="false">' + lineId + '</Reference>');
      props.forEach(function (p) { line('      <Reference ReferenceType="HasProperty">' + esc(nid + '.' + p[0]) + '</Reference>'); });
      line('    </References>');
      line('  </UAObject>');
      props.forEach(function (p) {
        var pid = nid + '.' + p[0];
        line('  <UAVariable NodeId="' + esc(pid) + '" BrowseName="1:' + p[0] + '" ParentNodeId="' + esc(nid) + '" DataType="String">');
        line('    <DisplayName>' + p[0] + '</DisplayName>');
        line('    <References>');
        line('      <Reference ReferenceType="HasTypeDefinition">i=68</Reference>');
        line('      <Reference ReferenceType="HasProperty" IsForward="false">' + esc(nid) + '</Reference>');
        line('    </References>');
        line('    ' + value('String', p[1]));
        line('  </UAVariable>');
      });
    });
    line('</UANodeSet>');
    return out.join('\n') + '\n';
  }

  return { nodeset: nodeset, modelUri: MODEL, version: '1.0.0' };
});

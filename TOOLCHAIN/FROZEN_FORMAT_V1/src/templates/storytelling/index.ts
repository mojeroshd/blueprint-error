// STORYTELLING REGISTRY — one line per component so parallel PRs never
// conflict. A component is listed here only after it is ported onto
// ./contract.ts, wired into a template that is already registered in
// src/templates.tsx TEMPLATES + src/contracts.json + the validator, and
// covered by tools/storytelling_render3_tests.py. See ./README.md.
export * from './contract';
export * from './motion';
export * from './text-lock.mjs';
export { TextLockedHighlight, splitSpans } from './TextLockedHighlight';
export * from './story-geometry.mjs';
export * from './story-palette';
export * from './DossierCastGrid';
export * from './PrimaryArtifactCard';
export * from './FlowNetworkDiagram';
export * from './MapLocationZoom';
export * from './CodeSpecTerminal';

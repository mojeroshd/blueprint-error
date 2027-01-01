export class LimitError extends Error {}
export function measureText(text: string, fontKey: string, fontSize: number, letterSpacing?: number): number;
export function wrapText(text: string, fontKey: string, fontSize: number, maxWidth: number, letterSpacing?: number): string[] | null;
export function fitText(text: string, opts: {fontKey: string; startSize: number; minSize: number; maxWidth: number; maxLines: number; letterSpacing?: number}): {size: number; lines: string[]; width: number; height: number; lineHeight: number};
export function registrationFor(shot: any, elements: any[]): {registration: any[]; registration_residuals: any[]};
export function chartRegistration(shot: any, chartEl: any): {records: any[]; residuals: any[]};
export function assertRegistrationComplete(shotId: string, elements: any[], registration: any[], residuals: any[]): void;
export function assertRegistrationClearance(shotId: string, registration: any[]): void;
export function layoutShot(shot: any, env: {width: number; height: number; fps: number}): {shot_id: string; template: string; elements: any[]};
export function layoutShotList(shotlist: any, env: {width: number; height: number; fps: number}): any[];
// Storytelling shot templates (owner 2027-01-01): the shared geometry
// DossierCastGrid / PrimaryArtifactCard paint (story-geometry.mjs).
export const STORY_TEMPLATES: Set<string>;
export function dossierGeometry(props: any, env?: {width: number; height: number}): any;
export function artifactGeometry(props: any, env?: {width: number; height: number}): any;
// Second storytelling set (owner 2027-01-01): FlowNetworkDiagram /
// MapLocationZoom / CodeSpecTerminal share the same geometry module.
export function flowGeometry(props: any, env?: {width: number; height: number}): any;
export function mapGeometry(props: any, env?: {width: number; height: number}): any;
export function codeGeometry(props: any, env?: {width: number; height: number}): any;

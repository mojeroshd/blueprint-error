// Types for story-geometry.mjs (storytelling shot templates, 2027-01-01).
export const STORY_FPS: number;
export type SpotlightCueLike = { fromFrame: number; index: number | null };
export type CueState = { current: number | null; previous: number | null; since: number; hasCue: boolean };
export function normalizeArtifactText(text: string): string;
export function findPhraseRange(text: string, phrase: string | undefined, occurrence?: number): [number, number] | null;
export function initialsOf(name: string): string;
export function lastNameOf(name: string): string;
export function stableHash(str: string): number;
export function monogramShadeIndex(name: string, count: number): number;
export function normalizeCues(cues: SpotlightCueLike[] | undefined, memberCount: number): SpotlightCueLike[];
export function resolveCue(frame: number, cues: SpotlightCueLike[]): CueState;
export function targetEmphasis(active: number | null | undefined, i: number): number;
export function cueEmphasis(state: CueState, i: number, t: number): number;
export function effectiveCues(props: { spotlight?: SpotlightCueLike[]; activeIndex?: number | null }, memberCount: number): SpotlightCueLike[];
export function lineSegments(lineText: string, lineStart: number, range: [number, number] | null): { text: string; start: number; end: number; hl: boolean }[];
export function createStoryGeometry(deps: any): { dossierGeometry: (props: any, env: { width: number; height: number }, L?: any) => any; artifactGeometry: (props: any, env: { width: number; height: number }, L?: any) => any };

/**
 * GEM Platform — Centralized Frontend Application State
 */

export const state = {
  sessionId: null,
  blueprint: null,
  simulatedMetrics: null,
  activeGaps: new Set(),
  allRoles: [],
  roleProfilesCache: {},
  selectedDomain: "Tất cả",
  exportTab: "readme",
  projectTopic: "",
  latestUserQuery: "",
  totalJds: 1732,
  totalAcceptedSkills: 31982,
  voiceRecognition: null,
  isVoiceListening: false,
};

export function resetSessionState() {
  state.sessionId = null;
  state.blueprint = null;
  state.simulatedMetrics = null;
  state.projectTopic = "";
  state.latestUserQuery = "";
  state.activeGaps.clear();
}

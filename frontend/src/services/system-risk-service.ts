import { apiClient } from "@/services/api";
import type { ArchitectureAnalysis, SystemAssessmentState, SystemComposition, SystemOptions } from "@/types/system-risk";

export const systemRiskService = {
  async analyze(id: string, composition: SystemComposition, mode: string | null = null, disabled_interface_keys: string[] = []): Promise<ArchitectureAnalysis> {
    return (await apiClient.post(`/risk-assessments/${id}/system/analyze`, {composition, mode, disabled_interface_keys})).data;
  },
  async get(id: string): Promise<SystemAssessmentState> {
    return (await apiClient.get(`/risk-assessments/${id}/system`)).data;
  },
  async options(id: string): Promise<SystemOptions> {
    return (await apiClient.get(`/risk-assessments/${id}/system/options`)).data;
  },
  async save(id: string, composition: SystemComposition, expectedDigest: string | null): Promise<SystemAssessmentState> {
    return (await apiClient.put(`/risk-assessments/${id}/system`, { composition, expected_digest: expectedDigest })).data;
  },
  async select(id: string): Promise<void> {
    await apiClient.post(`/risk-assessments/${id}/select-for-release`);
  },
  async export(id: string): Promise<void> {
    const { data } = await apiClient.get(`/risk-assessments/${id}/system/export`);
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const link = document.createElement("a"); link.href = url; link.download = `system-assessment-${id}.json`; link.click();
    URL.revokeObjectURL(url);
  },
};

import { beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import SystemRiskAssessment from "@/components/SystemRiskAssessment.vue";
import { systemRiskService } from "@/services/system-risk-service";
import type { RiskAssessmentDetailRead } from "@/types/risk-assessment";
import type { SystemAssessmentState } from "@/types/system-risk";

vi.mock("@/services/system-risk-service", () => ({systemRiskService: {get: vi.fn(), options: vi.fn(), save: vi.fn(), select: vi.fn(), export: vi.fn()}}));
vi.mock("@/services/risk-item-service", () => ({riskItemService: {update: vi.fn()}}));
const assessment = {id: "assessment", product_id: "station", product_release_id: "release", status: "draft"} as RiskAssessmentDetailRead;
const empty: SystemAssessmentState = {composition: null, digest: null, catalog_version: "sorting-station-1", candidates: [], blockers: [], sources_stale: false, sources: null, approved_snapshot: null};
const button = (wrapper: ReturnType<typeof mount>, text: string) => wrapper.findAll('button').find(b => b.text() === text)!;

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(systemRiskService.get).mockResolvedValue({...empty});
  vi.mocked(systemRiskService.options).mockResolvedValue({releases: [], assessments: [], documents: [], supplier_components: []});
});

describe("System integration assessment", () => {
  it("creates a sorting-station draft with repeated sensors and hosted software without claiming verification", async () => {
    const wrapper = mount(SystemRiskAssessment, {props: {assessment, risks: []}}); await flushPromises();
    await button(wrapper, "Start from sorting station example").trigger('click');
    expect(wrapper.text()).toContain("Illustrative architecture loaded");
    expect(wrapper.get('.setup-details').attributes('open')).toBeDefined();
    vi.mocked(systemRiskService.save).mockResolvedValue({...empty});
    await button(wrapper, "Save system setup").trigger('click'); await flushPromises();
    expect(systemRiskService.save).toHaveBeenCalledWith("assessment", expect.objectContaining({inventory_reviewed: false, interfaces_reviewed: false, residual_conclusion: "", claims: []}), null);
    const composition = vi.mocked(systemRiskService.save).mock.calls[0][1];
    expect(composition.components.filter(c => c.kind === "sensor")).toHaveLength(2);
    expect(composition.components.find(c => c.key === "APP")?.host_key).toBe("IPC");
  });

  it("preserves edited inputs when a stale-save conflict occurs", async () => {
    const wrapper = mount(SystemRiskAssessment, {props: {assessment, risks: []}}); await flushPromises();
    await button(wrapper, "Start from sorting station example").trigger('click');
    vi.mocked(systemRiskService.save).mockRejectedValue(new Error("The system baseline changed. Reload before saving."));
    await button(wrapper, "Save system setup").trigger('click'); await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain("Reload before saving");
    expect(wrapper.findAll('textarea').some(t => (t.element as HTMLTextAreaElement).value.includes("Sort objects"))).toBe(true);
  });

  it("shows source-change warnings and keeps approved versions locked", async () => {
    const composition = {schema_version: 1, intended_purpose: "Sort parts", boundary: "Station", deployment_conditions: "Cell", modes: ["normal"], components: [], interfaces: [], claims: [], coverage: [], inventory_reviewed: true, interfaces_reviewed: true, residual_conclusion: "Reviewed"} as const;
    vi.mocked(systemRiskService.get).mockResolvedValue({...empty, composition: JSON.parse(JSON.stringify(composition)), sources_stale: true, changed_sources: ["inventory"], blockers: ["Source context changed"]});
    const wrapper = mount(SystemRiskAssessment, {props: {assessment: {...assessment, status: "approved"}, risks: []}}); await flushPromises();
    expect(wrapper.text()).toContain("Changed inputs: inventory");
    expect(wrapper.get('fieldset').attributes('disabled')).toBeDefined();
    expect(wrapper.get('.setup-details').attributes('open')).toBeUndefined();
    expect((wrapper.get('.setup-details textarea').element as HTMLTextAreaElement).value).toBe("Sort parts");
    await button(wrapper, "Use for release gate and report").trigger('click'); await flushPromises();
    expect(systemRiskService.select).toHaveBeenCalledWith("assessment");
  });
});

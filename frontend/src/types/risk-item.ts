import type { SystemRiskReview } from "@/types/system-risk";
// CRANE — CRA Norm Engine
// Copyright (C) 2026 Ali Mohammad Hosseini
// SPDX-License-Identifier: AGPL-3.0-or-later
// This file is part of CRANE, free software under the GNU AGPL v3.0 or later.
// See <https://www.gnu.org/licenses/>.

export type RiskLevel = "low" | "medium" | "high" | "critical";

export type RiskItemStatus =
  | "open"
  | "in_progress"
  | "mitigated"
  | "accepted"
  | "closed";

export interface RiskItemRead {
  system_review?: SystemRiskReview | null;
  id: string;
  risk_assessment_id: string;
  title: string;
  description: string;
  threat_scenario: string;
  asset_affected: string;
  likelihood: RiskLevel;
  impact: RiskLevel;
  risk_level: RiskLevel;
  mitigation_plan: string;
  residual_risk_level: RiskLevel | null;
  status: RiskItemStatus;
  owner_user_id: string | null;
  due_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface RiskItemSummaryRead {
  id: string;
  risk_assessment_id: string;
  title: string;
  risk_level: RiskLevel;
  residual_risk_level: RiskLevel | null;
  status: RiskItemStatus;
}

export interface RiskItemCreate {
  system_review?: SystemRiskReview | null;
  risk_assessment_id: string;
  title: string;
  description: string;
  threat_scenario: string;
  asset_affected: string;
  likelihood: RiskLevel;
  impact: RiskLevel;
  risk_level: RiskLevel;
  mitigation_plan: string;
  residual_risk_level?: RiskLevel | null;
  status?: RiskItemStatus;
  owner_user_id?: string | null;
}

export interface RiskItemUpdate {
  system_review?: SystemRiskReview | null;
  title?: string;
  description?: string;
  threat_scenario?: string;
  asset_affected?: string;
  likelihood?: RiskLevel;
  impact?: RiskLevel;
  risk_level?: RiskLevel;
  mitigation_plan?: string;
  residual_risk_level?: RiskLevel | null;
  status?: RiskItemStatus;
  owner_user_id?: string | null;
  due_date?: string | null;
}

export type RiskItem = RiskItemRead;
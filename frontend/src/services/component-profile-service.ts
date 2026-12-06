import { apiClient } from '@/services/api';
import type { ComponentProfile, ComponentProfileLibrary, ComponentProfileWrite, ComponentUsage } from '@/types/component-profile';
export const componentProfileService = {
  async fromAssessment(id:string):Promise<ComponentProfileWrite & {source:{title:string;status:string;risk_count:number;preview_count:number}}> {return (await apiClient.get(`/component-profiles/from-assessment/${encodeURIComponent(id)}`)).data;},
  async usage(id:string):Promise<ComponentUsage[]> {return (await apiClient.get(`/component-profiles/${encodeURIComponent(id)}/usage`)).data;},
  async list(include_archived = false, source?: 'workspace'|'builtin'): Promise<ComponentProfileLibrary> {return (await apiClient.get('/component-profiles', {params: {include_archived,source}})).data;},
  async get(id: string): Promise<ComponentProfile> {return (await apiClient.get(`/component-profiles/${encodeURIComponent(id)}`)).data;},
  async create(payload: ComponentProfileWrite): Promise<ComponentProfile> {return (await apiClient.post('/component-profiles', payload)).data;},
  async revise(id: string, payload: ComponentProfileWrite): Promise<ComponentProfile> {return (await apiClient.post(`/component-profiles/${encodeURIComponent(id)}/revise`, payload)).data;},
  async archive(id: string, restore = false): Promise<ComponentProfile> {return (await apiClient.post(`/component-profiles/${encodeURIComponent(id)}/${restore ? 'restore' : 'archive'}`)).data;},
};

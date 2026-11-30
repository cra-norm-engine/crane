import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createMemoryHistory, createRouter } from 'vue-router';
import MyTasksView from '@/views/MyTasksView.vue';
import { taskService } from '@/services/task-service';
import type { TaskItem } from '@/types/task';
vi.mock('@/services/task-service', () => ({ taskService: { listMyTasks: vi.fn(), updateStatus: vi.fn(), complete: vi.fn() } }));
vi.mock('@/services/api', () => ({ apiClient: { get: vi.fn().mockResolvedValue({ data: [] }) } }));
const task = (id: string, fields: Partial<TaskItem> = {}): TaskItem => ({
  entity_id: id, entity_type: 'manual_task', title: id, parent_id: null, status: 'open', due_date: null,
  is_overdue: false, product_name: 'Example product', release_version: '1.0', severity: null,
  created_by_name: 'Owner', viewer_is_assignee: true, viewer_is_creator: true, can_update_status: true,
  ...fields,
});
const items = () => [
  task('Urgent review', { due_date: '2020-01-01', is_overdue: true, priority: 'high' }),
  task('Plan next release', { status: 'in_progress' }),
  task('Completed evidence', { status: 'completed', is_completed: true }),
  task('Delegated work', { viewer_is_assignee: false }),
  task('Archived work', { archived_at: '2026-01-01' }),
];
async function render() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', name: 'my-tasks', component: MyTasksView }] });
  await router.push('/');
  const wrapper = mount(MyTasksView, { attachTo: document.body, global: { plugins: [router], stubs: { TaskDrawer: true, AppModal: true } } });
  await flushPromises();
  return wrapper;
}
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(taskService.listMyTasks).mockResolvedValue(items());
});
describe('My Tasks board', () => {
  it('defaults to board with only my open work and preserves filters when switching layouts', async () => {
    const wrapper = await render();
    expect(wrapper.get('[aria-label="Task layout"] button').attributes('aria-pressed')).toBe('true');
    expect(wrapper.findAll('.board-card')).toHaveLength(2);
    expect(wrapper.get('.task-board').text()).not.toContain('Delegated work');
    expect(wrapper.get('.board-due').text()).toContain('2020');
    await wrapper.get('.sum-card').trigger('click');
    expect(wrapper.findAll('.board-card')).toHaveLength(1);
    await wrapper.get('[aria-label="Task layout"]').findAll('button')[1].trigger('click');
    expect(wrapper.findAll('.task-row')).toHaveLength(1);
    await wrapper.get('.clear-filters').trigger('click');
    expect(wrapper.findAll('.task-row')).toHaveLength(2);
    wrapper.unmount();
  });
  it('separates completed history and shows one empty state for unmatched filters', async () => {
    const wrapper = await render();
    await wrapper.get('.task-tabs').findAll('button')[2].trigger('click');
    await flushPromises();
    expect(wrapper.findAll('.board-card')).toHaveLength(1);
    expect(wrapper.get('.task-board').text()).toContain('Completed evidence');
    await wrapper.get('[aria-label="Search tasks"]').setValue('no match');
    expect(wrapper.findAll('.empty-panel')).toHaveLength(1);
    expect(wrapper.find('.task-board').exists()).toBe(false);
    await wrapper.get('.empty-panel button').trigger('click');
    expect(wrapper.findAll('.board-card')).toHaveLength(1);
    wrapper.unmount();
  });
  it('reports failed drag updates and does not silently move the card', async () => {
    vi.mocked(taskService.updateStatus).mockRejectedValue(new Error('Cannot update'));
    const wrapper = await render();
    await wrapper.get('.board-card').trigger('dragstart');
    await wrapper.findAll('.task-column-body')[1].trigger('drop');
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('Could not confirm');
    expect(wrapper.findAll('.task-column')[0].text()).toContain('Urgent review');
    wrapper.unmount();
  });
});

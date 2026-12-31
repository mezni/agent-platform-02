export type Team = { id: string; members_count: number; repos: string[]; agents: string[]; knowledge: string[] };
export type TeamDetail = Team & { members: { username: string; role: string }[] };
const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';
async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json() as Promise<T>;
}
export const teamsApi = { list: () => request<Team[]>('/teams'), get: (id: string) => request<TeamDetail>(`/teams/${encodeURIComponent(id)}`) };

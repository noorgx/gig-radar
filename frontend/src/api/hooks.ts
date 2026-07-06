import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";
import type {
  AuthStatus,
  Contract,
  Job,
  JobList,
  Profile,
  Rule,
  RuleInput,
  SavedSearch,
  SavedSearchInput,
  SyncRun,
} from "./types";

export interface JobFilters {
  q?: string;
  job_type?: string;
  min_score?: number;
  sort?: "score" | "posted_at";
  search_id?: number;
}

export function useJobs(filters: JobFilters) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  const qs = params.toString();
  return useQuery({
    queryKey: ["jobs", qs],
    queryFn: () => api.get<JobList>(`/jobs${qs ? `?${qs}` : ""}`),
  });
}

export function useJob(id: string | undefined) {
  return useQuery({
    queryKey: ["job", id],
    queryFn: () => api.get<Job>(`/jobs/${encodeURIComponent(id!)}`),
    enabled: Boolean(id),
  });
}

export function useProfile() {
  return useQuery({ queryKey: ["profile"], queryFn: () => api.get<Profile | null>("/profile") });
}

export function useContracts() {
  return useQuery({ queryKey: ["contracts"], queryFn: () => api.get<Contract[]>("/contracts") });
}

export function useAuthStatus() {
  return useQuery({ queryKey: ["auth"], queryFn: () => api.get<AuthStatus>("/auth/status") });
}

export function useLatestSync() {
  return useQuery({
    queryKey: ["sync-latest"],
    queryFn: () => api.get<SyncRun | null>("/sync/latest"),
    refetchInterval: (query) => (query.state.data?.status === "running" ? 1500 : false),
  });
}

export function useTriggerSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<SyncRun>("/sync"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["sync-latest"] }),
  });
}

export function useInvalidateData() {
  const queryClient = useQueryClient();
  return () => {
    queryClient.invalidateQueries({ queryKey: ["jobs"] });
    queryClient.invalidateQueries({ queryKey: ["profile"] });
    queryClient.invalidateQueries({ queryKey: ["contracts"] });
  };
}

export function useSearches() {
  return useQuery({ queryKey: ["searches"], queryFn: () => api.get<SavedSearch[]>("/searches") });
}

export function useSearchMutations() {
  const queryClient = useQueryClient();
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["searches"] });
  return {
    create: useMutation({
      mutationFn: (body: SavedSearchInput) => api.post<SavedSearch>("/searches", body),
      onSuccess: invalidate,
    }),
    update: useMutation({
      mutationFn: ({ id, ...body }: SavedSearchInput & { id: number }) =>
        api.put<SavedSearch>(`/searches/${id}`, body),
      onSuccess: invalidate,
    }),
    remove: useMutation({
      mutationFn: (id: number) => api.delete(`/searches/${id}`),
      onSuccess: invalidate,
    }),
  };
}

export function useRules() {
  return useQuery({ queryKey: ["rules"], queryFn: () => api.get<Rule[]>("/rules") });
}

export function useRuleMutations() {
  const queryClient = useQueryClient();
  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["rules"] });
    queryClient.invalidateQueries({ queryKey: ["jobs"] });
    queryClient.invalidateQueries({ queryKey: ["job"] });
  };
  return {
    create: useMutation({
      mutationFn: (body: RuleInput) => api.post<Rule>("/rules", body),
      onSuccess: invalidate,
    }),
    update: useMutation({
      mutationFn: ({ id, ...body }: RuleInput & { id: number }) => api.put<Rule>(`/rules/${id}`, body),
      onSuccess: invalidate,
    }),
    remove: useMutation({
      mutationFn: (id: number) => api.delete(`/rules/${id}`),
      onSuccess: invalidate,
    }),
  };
}

import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { datasetService } from '@/services/datasetService';
import { systemService } from '@/services/authService';
import { useWorkspaceStore } from '@/stores/workspaceStore';

export function useBackendHealth() {
  return useQuery({
    queryKey: ['system', 'health'],
    queryFn: ({ signal }) => systemService.health(signal),
    refetchInterval: 45000,
    retry: 1,
    staleTime: 25000,
  });
}

export function useDatasetsList(search?: string) {
  return useQuery({
    queryKey: ['datasets', { search: search || '' }],
    queryFn: () => datasetService.list({ page: 1, page_size: 100, search: search || undefined }),
    staleTime: 15000,
  });
}

export function useActiveDataset() {
  const { activeDatasetId, activeVersionId, setActiveDataset, setActiveVersion } = useWorkspaceStore();
  const listQuery = useDatasetsList();
  const datasets = listQuery.data?.items ?? [];

  // Auto-select the first available dataset if none is selected or the selected one no longer exists
  useEffect(() => {
    if (listQuery.isLoading || !listQuery.data) return;
    if (datasets.length === 0) {
      if (activeDatasetId !== null) setActiveDataset(null, null);
      return;
    }
    const exists = datasets.some((d) => d.id === activeDatasetId);
    if (!exists) {
      setActiveDataset(datasets[0].id, datasets[0].current_version_id);
    }
  }, [datasets, activeDatasetId, listQuery.isLoading, listQuery.data, setActiveDataset]);

  const detailQuery = useQuery({
    queryKey: ['dataset', activeDatasetId, activeVersionId],
    queryFn: () => datasetService.get(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
    staleTime: 15000,
  });

  const activeDataset = datasets.find((d) => d.id === activeDatasetId) ?? null;

  return {
    datasets,
    listQuery,
    activeDatasetId,
    activeVersionId,
    activeDataset,
    detail: detailQuery.data ?? null,
    detailQuery,
    setActiveDataset,
    setActiveVersion,
  };
}

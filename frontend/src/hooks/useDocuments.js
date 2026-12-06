import { useCallback, useEffect, useState } from "react";
import { documentsApi } from "../api/index.js";

const IN_PROGRESS = new Set(["pending", "processing"]);

export function useDocuments() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      setDocuments(await documentsApi.list());
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Poll only while something is still being processed.
  const hasPending = documents.some((doc) => IN_PROGRESS.has(doc.status));
  useEffect(() => {
    if (!hasPending) return undefined;
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, [hasPending, refresh]);

  const upload = useCallback(
    async (details) => {
      await documentsApi.upload(details);
      await refresh();
    },
    [refresh],
  );

  const remove = useCallback(async (id) => {
    await documentsApi.remove(id);
    setDocuments((current) => current.filter((doc) => doc.id !== id));
  }, []);

  const retry = useCallback(
    async (id) => {
      await documentsApi.retry(id);
      await refresh();
    },
    [refresh],
  );

  return { documents, loading, error, upload, remove, retry };
}

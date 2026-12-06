import { useCallback, useState } from "react";

// Shared pending/error handling for every form. Resolves to true on success.
export function useSubmit(action) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  const submit = useCallback(
    async (...args) => {
      setPending(true);
      setError("");
      try {
        await action(...args);
        return true;
      } catch (err) {
        setError(err.message);
        return false;
      } finally {
        setPending(false);
      }
    },
    [action],
  );

  return { submit, pending, error };
}

import { useCallback, useState } from "react";

export function useLiveAnnouncer() {
  const [message, setMessage] = useState("");

  const announce = useCallback((text: string) => {
    setMessage((previous) => (previous === text ? `${text}\u00a0` : text));
  }, []);

  return { message, announce };
}

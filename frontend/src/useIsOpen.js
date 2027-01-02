import { useEffect, useRef } from "react";

// Know if a screen is still open when a slow reply arrives.
// isOpen.current becomes false when the user leaves the screen.
export function useIsOpen() {
  const isOpen = useRef(true);
  useEffect(() => {
    isOpen.current = true;
    return () => {
      isOpen.current = false;
    };
  }, []);
  return isOpen;
}

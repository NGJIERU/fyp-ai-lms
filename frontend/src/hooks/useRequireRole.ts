"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";

export type MeResponse = {
  id: number;
  email: string;
  full_name?: string | null;
  role: string;
};

export function useRequireRole(allowedRoles: string[]) {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [authorized, setAuthorized] = useState(false);
  const [user, setUser] = useState<MeResponse | null>(null);
  // Pages pass a new array on every render, so compare the names to check only once
  const roles = allowedRoles.join(",");

  useEffect(() => {
    const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
    if (!token) {
      router.replace("/login");
      return;
    }

    let cancelled = false;

    async function validate() {
      try {
        const me = await apiFetch<MeResponse>("/api/v1/users/me", {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (cancelled) return;

        if (roles.split(",").includes(me.role)) {
          setUser(me);
          setAuthorized(true);
        } else {
          router.replace("/");
        }
      } catch (err) {
        if (!cancelled) {
          router.replace("/login");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    validate();

    return () => {
      cancelled = true;
    };
  }, [roles, router]);

  return { loading, authorized, user };
}

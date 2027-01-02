"use client";

import { ReactNode, useState } from "react";
import { openFile } from "@/lib/api";

interface MaterialLinkProps {
    url?: string | null;
    className?: string;
    title?: string;
    onClick?: () => void;
    children: ReactNode;
}

/** Opens a material in a new tab. Uploaded files have an API address and are fetched with the user's login. */
export default function MaterialLink({ url, className = "", title, onClick, children }: MaterialLinkProps) {
    const [opening, setOpening] = useState(false);
    const [error, setError] = useState<string | null>(null);

    if (!url) {
        return <span className={className} title={title}>{children}</span>;
    }

    if (!url.startsWith("/api/")) {
        return (
            <a href={url} target="_blank" rel="noreferrer" onClick={onClick} className={className} title={title}>
                {children}
            </a>
        );
    }

    const handleOpen = async () => {
        onClick?.();
        setOpening(true);
        setError(null);
        try {
            await openFile(url);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Could not open the file");
        } finally {
            setOpening(false);
        }
    };

    return (
        <>
            <button
                type="button"
                onClick={handleOpen}
                disabled={opening}
                className={`text-left disabled:opacity-60 ${className}`}
                title={title}
            >
                {children}
            </button>
            {error && <span role="alert" className="text-xs text-red-700">{error}</span>}
        </>
    );
}

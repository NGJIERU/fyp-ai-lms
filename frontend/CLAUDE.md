# frontend

Next.js 16 web app for students, lecturers and admins.

- `package.json`: Dependencies and the `dev`, `build`, `start` and `lint` commands.
- `package-lock.json`: Exact dependency versions (generated).
- `next.config.ts`: Next.js settings, including the proxy from `/api/*` to the backend.
- `tsconfig.json`: TypeScript settings; `@/` means `src/`.
- `eslint.config.mjs`: Lint rules.
- `postcss.config.mjs`: Tailwind CSS setup.
- `vercel.json`: Vercel build settings.
- `Dockerfile`: Production image, as an alternative to Vercel.
- `.dockerignore`: Files kept out of the image.
- `.gitignore`: Files kept out of git, including `.next` and `node_modules`.
- `.env.example`: Template for `.env.local`.
- `README.md`: Default Next.js starter notes.

Subfolders: `src` (source), `public` (icons).

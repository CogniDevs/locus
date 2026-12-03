# Room: Acme API

## Scope & Repositories
- **Primary Repo**: `~/projects/acme-api`
- **Stack**: TypeScript, Node.js 22, PostgreSQL, Vitest

## Key Commands
```bash
npm test
npm run lint
```

## Conventions & Guardrails
- Commit style: Conventional Commits (`feat(api): ...`, `fix(auth): ...`).
- Never skip integration tests when touching `src/auth/`.

## Related Loci
- Run `python scripts/search-kb.py "acme-api" --scope knowledge --compact`

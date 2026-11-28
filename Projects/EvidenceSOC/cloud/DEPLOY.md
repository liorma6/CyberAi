# Publish EvidenceSOC on Vercel Hobby

The deployed workspace can run while the team's computers are off. It runs the same Python detection, evidence lookup and case correlation as the local application. The live cloud briefing uses Meta Llama 3.3 70B through AI Gateway. The course report describes the separate local Ollama and RTX experiments.

## Prepare the source

From `Projects/EvidenceSOC`, run the following in PowerShell. The first command only needs Python. The second command signs into Vercel using your browser. The last command builds and publishes the prepared project. Select your personal **Hobby** scope, create or choose the **evidencesoc** project and keep the project directory at the default. Review the scope before confirming.

```powershell
python prepare_vercel.py
npx.cmd --yes vercel login
npx.cmd --yes vercel --cwd "./runs/vercel-project" --prod
```

The generator writes a project directory and `runs/EvidenceSOC-vercel.zip` containing the same sources. Publish that directory, which has the deployment manifest, Python entry point, pinned dependencies and public assets. Re-run the generator before subsequent deployments.

## Enable hosted imports and briefings

1. Within the project's **Storage** tab, create a Vercel **Blob** store with **Private** access and attach it to **Production**. Enable the standard `BLOB_READ_WRITE_TOKEN` variable for the project. The server uses this credential for verified datasets and issuing size-limited uploads.
2. In the team's **AI Gateway** dashboard, verify the team uses **Free tier**, has never purchased Gateway credits, and has automatic credit purchases turned off. Verify that `meta/llama-3.3-70b` is eligible for free credits on this team. If the free offering changes, the deterministic briefing can still be used. Keep the account on Hobby and free AI credit to avoid charges.
3. Under **Project Settings → Environment Variables**, set `EVIDENCESOC_FREE_AI` to `1` for Production after step 2. Vercel supplies the project's OIDC identity at runtime. A server-side `AI_GATEWAY_API_KEY` for the same free team is also supported.
4. Redeploy the project after connecting storage and changing environment variables. Open its production URL in a signed-out browser to check what the lecturer can access.

## Verify the public URL

- Open the desk. The bundled seed 42 produces **192 cases and 261 triggers**. Search for file 011, open an event and follow its source line.
- Open **Briefing → Ask cloud Llama**. A live answer shows its provider, model and runtime. If the provider or free allowance is unavailable, the template and evidence remain accessible within the hosting quota.
- Under **Import dataset**, download the seed 43 sample, then upload it. Open the resulting dataset link in a different browser. The seed, case list and source records should reload. Files up to 4 MiB pass through the API. Larger files go to private Blob and are verified by the same Python code, up to 12 MiB.
- Open **Slides**, **Report**, **Guided demo**, and a stage 7 rating form. Analyst decisions and pins are specific to the browser profile.
- Use synthetic log files. A dataset link grants access to anyone who knows it. Private Blob retains the manifest and three verified event streams. The team can remove uploads under `datasets/` in Storage and clear interrupted uploads under `incoming/`.

The free quotas apply across the Vercel team. Availability is subject to those quotas and provider uptime. Pricing and plan scope are documented in [Vercel Hobby](https://vercel.com/docs/plans/hobby), [Blob usage](https://vercel.com/docs/vercel-blob/usage-and-pricing), and [AI Gateway pricing](https://vercel.com/docs/ai-gateway/pricing).

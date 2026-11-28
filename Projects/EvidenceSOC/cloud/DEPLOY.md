# Publish EvidenceSOC on Vercel Hobby

The deployed workspace can run while the team's computers are off. It runs the same Python detection, evidence lookup and case correlation as the local application. The live cloud briefing uses Meta Llama 3.3 70B through AI Gateway. The course report describes the separate local Ollama and RTX experiments.

## Prepare the source

From `Projects/EvidenceSOC`, prepare the project in PowerShell. Sign in with your browser. On first setup, select your **Hobby** team and create or choose **evidencesoc**. The link is saved in the generated directory and persists when the generator is run again.

```powershell
python prepare_vercel.py
npx.cmd --yes vercel login
Set-Location -LiteralPath "./runs/vercel-project"
npx.cmd --yes vercel link
```

In the linked directory, enable large Python functions for Production, then deploy:

```powershell
npx.cmd vercel env add VERCEL_SUPPORT_LARGE_FUNCTIONS --environment production --value 1 --force --yes
if ($LASTEXITCODE -eq 0) { npx.cmd vercel --prod }
```

The scientific Python dependencies reached 239.55 MB on the first hosted build, above its 225 MB standard bundle threshold. The project enables Fluid compute in `vercel.json`. The Production variable opts into Vercel's large functions beta, which supports bundles up to 5 GB on eligible projects with Active CPU. It is a one-time team project setting. See [Vercel Functions limits](https://vercel.com/docs/functions/limitations#large-functions).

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

import {handleUpload} from "@vercel/blob/client";

export default async function handler(request, response) {
  response.setHeader("Cache-Control", "no-store");
  if (request.method !== "POST" || request.headers["x-evidencesoc"] !== "import" ||
      request.headers["sec-fetch-site"] === "cross-site" ||
      request.body?.type !== "blob.generate-client-token") {
    return response.status(403).json({error: "Start the upload from the EvidenceSOC workspace."});
  }
  try {
    const result = await handleUpload({
      request,
      body: request.body,
      onBeforeGenerateToken: async pathname => {
        if (!/^incoming\/[a-f0-9]{32}\.zip$/.test(pathname)) throw new Error("Invalid upload name");
        return {allowedContentTypes: ["application/zip"], maximumSizeInBytes: 12 * 1024 * 1024,
          addRandomSuffix: false, allowOverwrite: false, validUntil: Date.now() + 600000};
      }
    });
    return response.status(200).json(result);
  } catch {
    return response.status(400).json({error: "Upload could not start. Check the private store and its quota."});
  }
}

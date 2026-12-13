import {upload} from "@vercel/blob/client";

export async function stageUpload(file) {
  const token = crypto.randomUUID().replaceAll("-", "");
  await upload("incoming/" + token + ".zip", file, {
    access: "private",
    handleUploadUrl: "/api/blob-token",
    contentType: "application/zip",
    headers: {"X-EvidenceSOC": "import"}
  });
  return token;
}

import { RotateCw, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { useDocuments } from "../hooks/useDocuments.js";
import { useSubmit } from "../hooks/useSubmit.js";
import Field from "./Field.jsx";

const STATUS_LABEL = { pending: "Queued", processing: "Reading", ready: "Ready", failed: "Failed" };
const ACCESS_LABEL = { member: "Everyone", admin: "Admins only" };

function UploadForm({ onUpload }) {
  const formRef = useRef(null);
  const [accessLevel, setAccessLevel] = useState("member");
  const { submit, pending, error } = useSubmit(onUpload);

  const handleSubmit = async (event) => {
    event.preventDefault();
    const file = formRef.current.elements.file.files[0];
    if (file && (await submit({ file, accessLevel }))) formRef.current.reset();
  };

  return (
    <form ref={formRef} className="upload" onSubmit={handleSubmit}>
      <Field label="File (PDF, DOCX, TXT or Markdown, up to 10 MB)" name="file" type="file" accept=".pdf,.docx,.txt,.md" required />
      <Field label="Who can search it">
        {(id) => (
          <select id={id} value={accessLevel} onChange={(event) => setAccessLevel(event.target.value)}>
            {Object.entries(ACCESS_LABEL).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        )}
      </Field>
      <button className="btn btn--primary" disabled={pending}>
        <UploadCloud size={16} aria-hidden /> {pending ? "Uploading…" : "Upload"}
      </button>
      {error && <p role="alert" className="error">{error}</p>}
    </form>
  );
}

export default function DocumentsView() {
  const { isAdmin } = useAuth();
  const { documents, loading, error, upload, remove, retry } = useDocuments();
  const { submit: retryDocument, error: retryError } = useSubmit(retry);

  return (
    <section className="page">
      <h2>Documents</h2>
      {isAdmin && <UploadForm onUpload={upload} />}
      {(error || retryError) && <p role="alert" className="error">{error || retryError}</p>}

      {!loading && documents.length === 0 ? (
        <p className="muted">{isAdmin ? "Upload your first document to start asking questions." : "No documents have been shared with you yet."}</p>
      ) : (
        <ul className="rows">
          {documents.map((doc) => (
            <li key={doc.id} className="row">
              <div>
                <strong>{doc.title}</strong>
                <span className="muted"> {ACCESS_LABEL[doc.access_level]}</span>
                {doc.error && <p className="error">{doc.error}</p>}
              </div>
              <span className={`status status--${doc.status}`}>{STATUS_LABEL[doc.status]}</span>
              {isAdmin && doc.status === "failed" && (
                <button className="btn btn--ghost btn--small" onClick={() => retryDocument(doc.id)}>
                  <RotateCw size={14} aria-hidden /> Retry
                </button>
              )}
              {isAdmin && (
                <button className="icon-btn" aria-label={`Delete ${doc.title}`} onClick={() => remove(doc.id)}>
                  <Trash2 size={16} aria-hidden />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

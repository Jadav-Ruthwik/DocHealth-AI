import { useEffect, useState } from "react";
import { Camera, Loader2, Save, Trash2, UserRound } from "lucide-react";
import api, { messageFromError } from "../services/api";

export function ProfileAvatar({ user, size = "small" }) {
  const dimension = size === "large" ? "h-24 w-24 text-3xl" : "h-9 w-9 text-sm";
  const initials = (user?.display_name || user?.email || "U")
    .split(/[\s@]+/).filter(Boolean).slice(0, 2)
    .map((part) => part[0].toUpperCase()).join("");
  return user?.avatar_url ? (
    <img src={user.avatar_url} alt="Profile avatar" className={`${dimension} shrink-0 rounded-full border border-slate-200 object-cover`} />
  ) : (
    <span aria-label="Default profile avatar" className={`${dimension} flex shrink-0 items-center justify-center rounded-full bg-blue-100 font-bold text-blue-700`}>
      {initials || <UserRound size={20}/>}
    </span>
  );
}

export default function ProfileSettings({ user, onProfileChange }) {
  const [name, setName] = useState(user.display_name || "");
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => { setName(user.display_name || ""); }, [user.display_name]);
  const clearStatus = () => { setError(""); setMessage(""); };

  const saveName = async (event) => {
    event.preventDefault();
    clearStatus();
    if (name.trim().length < 2 || name.trim().length > 60) {
      setError("Name must contain 2–60 characters.");
      return;
    }
    setSaving(true);
    try {
      const result = await api.post("/api/profile/name", { display_name: name.trim() });
      onProfileChange(result.data);
      setMessage("Name updated successfully.");
    } catch (err) { setError(messageFromError(err)); }
    finally { setSaving(false); }
  };

  const uploadPhoto = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    clearStatus();
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("Choose a JPG, PNG or WebP photo."); return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setError("Photo must be 2 MB or less."); return;
    }
    const body = new FormData();
    body.append("file", file);
    setUploading(true);
    try {
      const result = await api.post("/api/profile/avatar", body);
      onProfileChange(result.data);
      setMessage("Profile photo updated successfully.");
    } catch (err) { setError(messageFromError(err)); }
    finally { setUploading(false); }
  };

  const deletePhoto = async () => {
    clearStatus();
    setDeleting(true);
    try {
      const result = await api.delete("/api/profile/avatar");
      onProfileChange(result.data);
      setMessage("Profile photo removed.");
    } catch (err) { setError(messageFromError(err)); }
    finally { setDeleting(false); }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
        <UserRound size={20} className="text-blue-600" /> My profile
      </h2>
      <p className="mt-2 text-sm text-slate-500">Update the name and picture shown in your workspace.</p>
      <div className="mt-6 flex flex-wrap items-center gap-5">
        <ProfileAvatar user={user} size="large" />
        <div className="flex flex-wrap items-center gap-3">
          <label className={`inline-flex cursor-pointer items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 ${uploading ? "pointer-events-none opacity-60" : ""}`}>
            {uploading ? <Loader2 size={17} className="animate-spin" /> : <Camera size={17}/>}
            {uploading ? "Uploading..." : "Change photo"}
            <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" disabled={uploading || deleting} onChange={uploadPhoto} />
          </label>
          {user.avatar_url && (
            <button type="button" onClick={deletePhoto} disabled={deleting || uploading}
              className="inline-flex items-center gap-2 rounded-xl border border-red-200 px-4 py-2.5 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50">
              {deleting ? <Loader2 size={17} className="animate-spin"/> : <Trash2 size={17} />} Remove photo
            </button>
          )}
          <p className="w-full text-xs text-slate-400">JPG, PNG or WebP · Max 2 MB. Pictures are resized for your account.</p>
        </div>
      </div>
      <form onSubmit={saveName} className="mt-7 max-w-lg space-y-3">
        <label htmlFor="profile-name" className="block text-sm font-semibold text-slate-700">Display name</label>
        <input id="profile-name" value={name} onChange={(event) => setName(event.target.value)}
          placeholder="Your full name" minLength={2} maxLength={60} required
          className="w-full rounded-xl border border-slate-200 px-4 py-3 text-slate-900 outline-none focus:border-blue-500" />
        <p className="text-xs text-slate-400">Sign-in email: {user.email} (cannot be changed here)</p>
        <button type="submit" disabled={saving || name.trim() === (user.display_name || "")}
          className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">
          {saving ? <Loader2 size={17} className="animate-spin" /> : <Save size={17} />}
          {saving ? "Saving..." : "Save name"}
        </button>
      </form>
      {message && <p role="status" className="mt-4 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>}
      {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    </section>
  );
}

import { useId } from "react";

export default function Field({ label, children, ...inputProps }) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children ? children(id) : <input id={id} {...inputProps} />}
    </div>
  );
}

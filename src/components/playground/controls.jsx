// Button and Input adapted from shadcn/ui c666d3cf (MIT). See NOTICE.md.
import { createContext, useContext } from "react";

export const Labels = createContext(null);
export const useLabels = () => useContext(Labels);

export function Button({ className = "", variant = "ghost", size = "default", ...props }) {
  return (
    <button type="button" data-slot="button" data-variant={variant} data-size={size}
      className={`cn-button cn-button-variant-${variant} cn-button-size-${size} ${className}`} {...props} />
  );
}

export function Input({ className = "", type = "text", ...props }) {
  return (
    <input type={type} data-slot="input" autoComplete="off" spellCheck={false}
      className={`cn-input ${className}`} {...props} />
  );
}

export function Switches({ label, items, value, onChange }) {
  return (
    <div className="pg-switches" role="group" aria-label={label}>
      {items.map(([key, text]) => (
        <Button key={key} size="small" aria-pressed={value === key} onClick={() => onChange(key)}>{text}</Button>
      ))}
    </div>
  );
}

export function Field({ label, id, children, hint, wide = false }) {
  return <div className={wide ? "pg-field pg-wide" : "pg-field"}>
    <label htmlFor={id}>{label}</label>
    {children}
    {hint && <small id={id + "-hint"}>{hint}</small>}
  </div>;
}

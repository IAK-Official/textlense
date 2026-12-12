export default function ErrorMessage({ children }) {
  return (
    <p role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-red-800">
      {children}
    </p>
  );
}

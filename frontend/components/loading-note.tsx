export function LoadingNote({ children }: { children: React.ReactNode }) {
  return (
    <p role="status" className="py-12 text-center text-muted-foreground">
      {children}
      <span className="mt-1 block text-sm">The first load can take up to a minute.</span>
    </p>
  );
}

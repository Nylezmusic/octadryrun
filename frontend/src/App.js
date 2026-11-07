import "@/App.css";
import { Toaster } from "sonner";
import { Loader2 } from "lucide-react";
import { AuthProvider, useAuth } from "./context/Auth";
import Login from "./components/os/Login";
import Desktop from "./components/os/Desktop";

const Gate = () => {
  const { user } = useAuth();
  if (user === null) return <div className="wallpaper flex h-screen items-center justify-center"><Loader2 className="animate-spin text-violet-400" /></div>;
  return user ? <Desktop /> : <Login />;
};

export default function App() {
  return (
    <AuthProvider>
      <Gate />
      <Toaster theme="dark" position="top-right" toastOptions={{ style: { background: "#160a2c", border: "1px solid rgba(168,85,247,.3)", color: "#f3e8ff" } }} />
    </AuthProvider>
  );
}

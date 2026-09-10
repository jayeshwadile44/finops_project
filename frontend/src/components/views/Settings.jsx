import { useTheme } from '../../context/ThemeContext';
import { Settings as SettingsIcon, Palette, User, Bell, Key } from 'lucide-react';

export default function Settings() {
  const { theme, changeTheme } = useTheme();

  const themes = [
    { id: 'dark', name: 'Dark Blue (Apptio Style)', color: 'bg-slate-900 border-blue-600' },
    { id: 'slate', name: 'Slate Gray', color: 'bg-slate-800 border-slate-500' },
    { id: 'light', name: 'Light Mode', color: 'bg-slate-100 border-slate-300' },
  ];

  return (
    <div className="space-y-6 slide-up">
      <div className="flex flex-col justify-between gap-4 bg-finops-card p-5 rounded-xl border border-finops-border shadow-sm">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <SettingsIcon className="text-finops-primary" /> Application Settings
        </h2>
        <p className="text-sm text-finops-textMuted">Preferences, themes, and configuration for your FinOps Dashboard.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Sidebar */}
        <div className="glass-panel p-4 flex flex-col gap-2">
          <button className="flex items-center gap-3 px-4 py-3 rounded-lg bg-finops-primary/10 text-finops-primary font-medium border border-finops-primary/20">
            <Palette size={18} /> Appearance
          </button>
          <button className="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-finops-bg/50 text-finops-textMuted transition-colors">
            <User size={18} /> Profile & Account
          </button>
          <button className="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-finops-bg/50 text-finops-textMuted transition-colors">
            <Bell size={18} /> Notifications
          </button>
          <button className="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-finops-bg/50 text-finops-textMuted transition-colors">
            <Key size={18} /> API Keys
          </button>
        </div>

        {/* Right Content */}
        <div className="lg:col-span-2 glass-panel p-6 space-y-6">
          <h3 className="text-lg font-semibold text-white border-b border-finops-border pb-3">Theme Selection</h3>
          
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {themes.map((t) => (
              <button
                key={t.id}
                onClick={() => changeTheme(t.id)}
                className={`flex flex-col items-center justify-center gap-3 p-4 rounded-xl border-2 transition-all ${
                  theme === t.id 
                    ? 'border-finops-primary bg-finops-primary/5 shadow-glow' 
                    : 'border-finops-border bg-finops-bg/50 hover:border-finops-borderHighlight hover:bg-finops-bg'
                }`}
              >
                <div className={`w-12 h-12 rounded-full border-2 ${t.color}`}></div>
                <span className={`text-sm font-medium ${theme === t.id ? 'text-finops-text' : 'text-finops-textMuted'}`}>
                  {t.name}
                </span>
                {theme === t.id && (
                  <span className="text-xs bg-finops-primary text-white px-2 py-0.5 rounded-full mt-1">Active</span>
                )}
              </button>
            ))}
          </div>

          <p className="text-xs text-finops-textMuted mt-4 bg-finops-bg p-3 rounded-lg border border-finops-border">
            Note: Changing the theme will instantly update the entire application styling. Preferences are saved automatically to your local browser storage.
          </p>
        </div>
      </div>
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { getMetrics } from '../api/client';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { TrendingUp, Award, Target, BookOpen } from 'lucide-react';

export default function LearningDashboard() {
  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const data = await getMetrics();
        setMetrics(data.metrics);
      } catch (error) {
        console.error("Failed to load metrics", error);
      } finally {
        setLoading(false);
      }
    };
    fetchMetrics();
  }, []);

  return (
    <div className="p-8 h-full flex flex-col animate-fade-in overflow-y-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white flex items-center gap-3">
          <TrendingUp className="text-accent" size={32} /> Learning Loop Dashboard
        </h1>
        <p className="text-textMuted mt-2">Track the agent's performance improvements across self-reflection iterations.</p>
      </div>

      {loading ? (
        <div className="flex-1 flex items-center justify-center">
          <div className="animate-spin text-primary"><TrendingUp size={32} /></div>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Top Stat Cards */}
          <div className="grid grid-cols-3 gap-6">
            <div className="glass-panel p-6 rounded-xl flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-blue-500/10 text-blue-400 flex items-center justify-center">
                <Target size={24} />
              </div>
              <div>
                <p className="text-textMuted text-sm font-medium">Final Section Accuracy</p>
                <p className="text-2xl font-bold text-white">{metrics[metrics.length-1]?.sec_acc}%</p>
              </div>
            </div>
            
            <div className="glass-panel p-6 rounded-xl flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
                <Award size={24} />
              </div>
              <div>
                <p className="text-textMuted text-sm font-medium">Final Reward Score</p>
                <p className="text-2xl font-bold text-white">{metrics[metrics.length-1]?.reward}%</p>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-xl flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-purple-500/10 text-purple-400 flex items-center justify-center">
                <BookOpen size={24} />
              </div>
              <div>
                <p className="text-textMuted text-sm font-medium">Lessons Learned</p>
                <p className="text-2xl font-bold text-white">10</p>
              </div>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-2 gap-6 h-80">
            <div className="glass-panel p-6 rounded-xl flex flex-col">
              <h2 className="text-lg font-semibold text-white mb-4">Improvement Curve (Reward & Accuracy)</h2>
              <div className="flex-1">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={metrics}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="iteration" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" domain={[0, 100]} />
                    <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }} />
                    <Legend />
                    <Line type="monotone" dataKey="reward" name="Reward Score" stroke="#3b82f6" strokeWidth={3} dot={{ r: 6 }} activeDot={{ r: 8 }} />
                    <Line type="monotone" dataKey="sec_acc" name="Section Accuracy" stroke="#10b981" strokeWidth={3} dot={{ r: 6 }} activeDot={{ r: 8 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-xl flex flex-col">
              <h2 className="text-lg font-semibold text-white mb-4">Edit Distance to Target (Lower is Better)</h2>
              <div className="flex-1">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={metrics}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="iteration" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" />
                    <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }} cursor={{ fill: '#334155', opacity: 0.4 }} />
                    <Legend />
                    <Bar dataKey="edit_dist" name="Edit Distance %" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

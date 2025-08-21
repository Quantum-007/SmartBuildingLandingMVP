import React, { useState } from 'react';
import { User, Heart, Brain, Zap, Coffee, Target, Users, TrendingUp, MessageCircle, Eye, EyeOff } from 'lucide-react';

const PlayerCard = () => {
  const [currentUser] = useState({
    id: 1,
    name: "Alex Johnson",
    role: "Senior Developer",
    team: "Platform Engineering",
    avatar: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=100&h=100&fit=crop&crop=face",
    skills: ["React", "Node.js", "System Design", "Team Leadership"],
    focusArea: "Building scalable microservices architecture",
    joinDate: "March 2023"
  });

  const [dailyCheck, setDailyCheck] = useState({
    energy: 4,
    mood: 4,
    stress: 2,
    focus: 5,
    motivation: 4,
    isPublic: true,
    note: ""
  });

  const [teamMembers] = useState([
    {
      id: 2,
      name: "Sarah Chen",
      role: "Product Manager",
      team: "Platform Engineering",
      avatar: "https://images.unsplash.com/photo-1494790108755-2616b612b786?w=100&h=100&fit=crop&crop=face",
      dailyCheck: { energy: 5, mood: 4, stress: 1, focus: 5, motivation: 5, isPublic: true },
      skills: ["Product Strategy", "User Research", "Data Analysis"],
      focusArea: "Improving user onboarding experience"
    },
    {
      id: 3,
      name: "Marcus Rodriguez",
      role: "DevOps Engineer",
      team: "Platform Engineering",
      avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&h=100&fit=crop&crop=face",
      dailyCheck: { energy: 3, mood: 3, stress: 4, focus: 4, motivation: 3, isPublic: true },
      skills: ["Kubernetes", "AWS", "CI/CD", "Monitoring"],
      focusArea: "Optimizing deployment pipeline performance"
    },
    {
      id: 4,
      name: "Emily Watson",
      role: "UX Designer",
      team: "Design",
      avatar: "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=100&h=100&fit=crop&crop=face",
      dailyCheck: { energy: 4, mood: 5, stress: 2, focus: 4, motivation: 5, isPublic: false },
      skills: ["Figma", "User Research", "Prototyping", "Design Systems"],
      focusArea: "Redesigning the mobile app interface"
    }
  ]);

  const moodEmojis = {
    1: "😔", 2: "😕", 3: "😐", 4: "😊", 5: "😄"
  };

  const getScoreColor = (score) => {
    if (score >= 4) return "text-green-600 bg-green-100";
    if (score >= 3) return "text-yellow-600 bg-yellow-100";
    return "text-red-600 bg-red-100";
  };

  const handleDailyCheckUpdate = (field, value) => {
    setDailyCheck(prev => ({ ...prev, [field]: value }));
  };

  const MetricSlider = ({ label, value, onChange, icon: Icon }) => (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Icon className="w-4 h-4 text-gray-600" />
          <span className="text-sm font-medium text-gray-700">{label}</span>
        </div>
        <span className={`text-sm px-2 py-1 rounded-full ${getScoreColor(value)}`}>
          {value}/5
        </span>
      </div>
      <input
        type="range"
        min="1"
        max="5"
        value={value}
        onChange={(e) => onChange(parseInt(e.target.value))}
        className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer slider"
      />
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Personal Player Card */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center space-x-4 mb-6">
          <img
            src={currentUser.avatar}
            alt={currentUser.name}
            className="w-16 h-16 rounded-full object-cover"
          />
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900">{currentUser.name}</h3>
            <p className="text-gray-600">{currentUser.role}</p>
            <p className="text-sm text-gray-500">{currentUser.team}</p>
          </div>
          <div className="text-right">
            <div className="text-2xl mb-1">{moodEmojis[dailyCheck.mood]}</div>
            <div className="text-xs text-gray-500">Today's Mood</div>
          </div>
        </div>

        {/* Daily Check-in */}
        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h4 className="font-medium text-gray-900">Daily Check-in</h4>
            <div className="flex items-center space-x-2">
              <button
                onClick={() => handleDailyCheckUpdate('isPublic', !dailyCheck.isPublic)}
                className={`flex items-center space-x-1 text-xs px-2 py-1 rounded-full ${
                  dailyCheck.isPublic ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'
                }`}
              >
                {dailyCheck.isPublic ? <Eye className="w-3 h-3" /> : <EyeOff className="w-3 h-3" />}
                <span>{dailyCheck.isPublic ? 'Public' : 'Private'}</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <MetricSlider
              label="Energy Level"
              value={dailyCheck.energy}
              onChange={(value) => handleDailyCheckUpdate('energy', value)}
              icon={Zap}
            />
            <MetricSlider
              label="Mood"
              value={dailyCheck.mood}
              onChange={(value) => handleDailyCheckUpdate('mood', value)}
              icon={Heart}
            />
            <MetricSlider
              label="Stress Level"
              value={dailyCheck.stress}
              onChange={(value) => handleDailyCheckUpdate('stress', value)}
              icon={Brain}
            />
            <MetricSlider
              label="Focus"
              value={dailyCheck.focus}
              onChange={(value) => handleDailyCheckUpdate('focus', value)}
              icon={Target}
            />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              Optional Note (visible to team if public)
            </label>
            <textarea
              value={dailyCheck.note}
              onChange={(e) => handleDailyCheckUpdate('note', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
              rows={2}
              placeholder="How are you feeling today? Any blockers or wins to share?"
            />
          </div>
        </div>

        {/* Skills & Focus */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h4 className="font-medium text-gray-900 mb-3">Skills</h4>
            <div className="flex flex-wrap gap-2">
              {currentUser.skills.map((skill, index) => (
                <span
                  key={index}
                  className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>
          <div>
            <h4 className="font-medium text-gray-900 mb-3">Current Focus</h4>
            <p className="text-sm text-gray-600">{currentUser.focusArea}</p>
          </div>
        </div>
      </div>

      {/* Team Overview */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-gray-900">Team Pulse</h3>
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <Users className="w-4 h-4" />
            <span>{teamMembers.filter(m => m.dailyCheck.isPublic).length} members sharing</span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {teamMembers.filter(member => member.dailyCheck.isPublic).map((member) => (
            <div key={member.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center space-x-3 mb-3">
                <img
                  src={member.avatar}
                  alt={member.name}
                  className="w-10 h-10 rounded-full object-cover"
                />
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-gray-900 truncate">{member.name}</div>
                  <div className="text-xs text-gray-500 truncate">{member.role}</div>
                </div>
                <div className="text-lg">{moodEmojis[member.dailyCheck.mood]}</div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Energy</span>
                  <span className={`px-1 py-0.5 rounded ${getScoreColor(member.dailyCheck.energy)}`}>
                    {member.dailyCheck.energy}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Focus</span>
                  <span className={`px-1 py-0.5 rounded ${getScoreColor(member.dailyCheck.focus)}`}>
                    {member.dailyCheck.focus}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Stress</span>
                  <span className={`px-1 py-0.5 rounded ${
                    member.dailyCheck.stress <= 2 ? 'text-green-600 bg-green-100' :
                    member.dailyCheck.stress <= 3 ? 'text-yellow-600 bg-yellow-100' :
                    'text-red-600 bg-red-100'
                  }`}>
                    {member.dailyCheck.stress}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Motivation</span>
                  <span className={`px-1 py-0.5 rounded ${getScoreColor(member.dailyCheck.motivation)}`}>
                    {member.dailyCheck.motivation}
                  </span>
                </div>
              </div>

              <div className="mt-3 pt-3 border-t border-gray-100">
                <div className="text-xs text-gray-600 mb-1">Focus Area:</div>
                <div className="text-xs text-gray-800">{member.focusArea}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Team Analytics */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-6">Team Analytics</h3>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "Avg Energy", value: "4.0", trend: "+0.2", color: "text-green-600" },
            { label: "Avg Mood", value: "4.3", trend: "+0.1", color: "text-green-600" },
            { label: "Avg Stress", value: "2.3", trend: "-0.3", color: "text-green-600" },
            { label: "Avg Focus", value: "4.3", trend: "+0.4", color: "text-green-600" }
          ].map((metric, index) => (
            <div key={index} className="text-center">
              <div className="text-2xl font-bold text-gray-900">{metric.value}</div>
              <div className="text-sm text-gray-600">{metric.label}</div>
              <div className={`text-xs ${metric.color} flex items-center justify-center space-x-1`}>
                <TrendingUp className="w-3 h-3" />
                <span>{metric.trend}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default PlayerCard;


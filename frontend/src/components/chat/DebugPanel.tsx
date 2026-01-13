
import React, { useState } from 'react';
import type { RankedOffer } from '../../types';
import './DebugPanel.css';

interface DebugPanelProps {
    rawSql?: string;
    offers?: RankedOffer[];
}

export const DebugPanel: React.FC<DebugPanelProps> = ({ rawSql, offers }) => {
    const [isExpanded, setIsExpanded] = useState(false);

    if (!rawSql && (!offers || offers.length === 0)) return null;

    return (
        <div className="debug-panel glass">
            <div
                className="debug-header"
                onClick={() => setIsExpanded(!isExpanded)}
            >
                <div className="debug-title">
                    <span className="debug-icon">🛠️</span>
                    Debug Info
                </div>
                <div className="debug-toggle">
                    {isExpanded ? '▼' : '▶'}
                </div>
            </div>

            {isExpanded && (
                <div className="debug-content">
                    {rawSql && (
                        <div className="debug-section">
                            <h4>Raw Postgres Query</h4>
                            <pre className="code-block sql">
                                {rawSql}
                            </pre>
                        </div>
                    )}

                    {offers && offers.length > 0 && (
                        <div className="debug-section">
                            <h4>Substitution Logic</h4>
                            <div className="substitution-log">
                                {offers.map((ranked, idx) => {
                                    const offer = ranked.offer;
                                    if (!offer.substitutions || offer.substitutions.length === 0) {
                                        return (
                                            <div key={idx} className="sub-log-item exact-match">
                                                <span className="log-rank">#{ranked.rank}</span>
                                                <span className="log-resort">{offer.resort.name}</span>
                                                <span className="log-type">Exact Match</span>
                                            </div>
                                        );
                                    }
                                    return (
                                        <div key={idx} className="sub-log-item substitution">
                                            <div className="log-header">
                                                <span className="log-rank">#{ranked.rank}</span>
                                                <span className="log-resort">{offer.resort.name}</span>
                                            </div>
                                            <div className="sub-details">
                                                {offer.substitutions.map((sub, sIdx) => (
                                                    <div key={sIdx} className="sub-detail-row">
                                                        <span className="sub-tag">{sub.substitution_type}</span>
                                                        <span className="sub-impact">Score: {sub.impact_score > 0 ? '+' : ''}{sub.impact_score}</span>
                                                        <div className="sub-reason">{sub.reason}</div>
                                                        <div className="sub-change">
                                                            {String(sub.original_value)} ➔ {String(sub.substituted_value)}
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

import React from 'react';
import './SubstitutionBadge.css';

// Assuming SubstitutionType is string or enum. 
// If it's imported from types, we should do that, but for now I'll treat it as string 
// to avoid strict type dependency issues if the enum names match exactly.
// I will verify the exact enum values from the tasks, but usually they match the keys.

export interface SubstitutionBadgeProps {
    type: string;
}

const TYPE_CONFIG: Record<string, { label: string; className: string }> = {
    'UNIT_UPGRADE': { label: 'Upgrade Included', className: 'unit-upgrade' },
    'DESTINATION_SIMILAR': { label: 'Similar Vibe', className: 'destination-similar' },
    'POINTS_TO_CASH': { label: 'Cash Saver', className: 'points-to-cash' },
    'DATE_SHIFT': { label: 'Better Availability', className: 'date-shift' },
    'GUEST_CERT_WAIVER': { label: 'Fee Waived', className: 'guest-cert-waiver' },
};

export const SubstitutionBadge: React.FC<SubstitutionBadgeProps> = ({ type }) => {
    const config = TYPE_CONFIG[type] || { label: type.replace(/_/g, ' '), className: 'unknown' };

    return (
        <span className={`substitution-badge ${config.className}`}>
            {config.label}
        </span>
    );
};

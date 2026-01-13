import React from 'react';
import { format } from 'date-fns';
import type { ChatMessage } from '../../types';
import './MessageBubble.css';

interface MessageBubbleProps {
    message: ChatMessage;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
    const isUser = message.type === 'user';
    const isSystem = message.type === 'system';

    return (
        <div className={`message-bubble ${isUser ? 'message-user' : 'message-agent'} ${isSystem ? 'message-system' : ''}`}>
            <div className="message-content">
                {!isUser && !isSystem && (
                    <div className="message-avatar">
                        <span className="avatar-icon">🤖</span>
                    </div>
                )}
                <div className="message-body">
                    <div className="message-text">{message.content}</div>
                    <div className="message-timestamp">
                        {format(message.timestamp, 'h:mm a')}
                    </div>
                </div>
                {isUser && (
                    <div className="message-avatar">
                        <span className="avatar-icon">👤</span>
                    </div>
                )}
            </div>
        </div>
    );
};

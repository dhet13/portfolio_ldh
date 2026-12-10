// A2UI 카드 렌더러: 처음 카드가 올 때 한 번만 불러옴
const A2UI_SRC = document.currentScript?.dataset.a2uiSrc;
let a2uiProcessor = null;
async function getA2ui(onSurface) {
    if (!a2uiProcessor && A2UI_SRC) {
        const { basicCatalog, MessageProcessor } = await import(A2UI_SRC);
        a2uiProcessor = new MessageProcessor([basicCatalog], (action) => {
            // 카드 버튼: 해당 섹션으로 이동 (모바일에서는 채팅을 닫음)
            const ev = action?.event || action;
            const href = ev?.context?.href;
            if (href && href.startsWith('#')) {
                if (innerWidth < 1024 && window.setChatOpen) window.setChatOpen(false);
                document.querySelector(href)?.scrollIntoView({ behavior: 'smooth' });
            }
        });
        a2uiProcessor.onSurfaceCreated((surface) => a2uiProcessor._onSurface?.(surface));
    }
    if (a2uiProcessor) a2uiProcessor._onSurface = onSurface;
    return a2uiProcessor;
}

document.addEventListener('DOMContentLoaded', function() {
    const chatInput = document.getElementById('chat-input');
    const sendButton = document.getElementById('send-button');
    const chatMessages = document.getElementById('chat-messages');

    // --- 페이지 로드 시 대화 기록 및 질문 수 불러오기 ---
    loadChatHistory();

    // 전송 버튼 클릭 또는 Enter 키 입력 시 sendMessage 함수 호출
    sendButton.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    function sendMessage() {
        const messageText = chatInput.value.trim();
        if (messageText === '') return;

        appendMessage(messageText, 'user-message');
        chatInput.value = '';

        // AI 응답을 담을 메시지 div 생성 (미리 생성, 내용은 비움)
        const aiMessageDiv = document.createElement('div');
        aiMessageDiv.classList.add('message', 'ai-message');
        aiMessageDiv.innerHTML = '';

        let isFirstChunk = true;
        let textBuffer = ''; // 표시 대기 중인 텍스트
        let typingInterval = null; // 타이핑 interval 참조

        // 타이핑 interval 시작 (한 번만 실행)
        function startTyping() {
            if (typingInterval !== null) return; // 이미 실행 중이면 무시

            typingInterval = setInterval(() => {
                if (textBuffer.length > 0) {
                    const char = textBuffer.charAt(0);
                    textBuffer = textBuffer.substring(1);

                    aiMessageDiv.textContent += char;
                    chatMessages.scrollTop = chatMessages.scrollHeight;
                }
                // 버퍼가 비어도 interval은 계속 실행 (새 청크 대기)
            }, 30); // 30ms per character
        }

        fetch('/chat/send/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ message: messageText })
        })
        .then(response => {
            const contentType = response.headers.get('Content-Type') || '';

            if (contentType.includes('application/json') && !contentType.includes('text/event-stream')) {
                return response.json().then(data => {
                    if (data.notice) {
                        appendMessage(data.notice, 'ai-message', 'notice');
                    } else if (data.error) {
                        appendMessage(data.error, 'ai-message', 'error');
                    }
                    if (data.remaining !== undefined) {
                        updateRemainingCount(data.remaining);
                    }
                });
            }

            const reader = response.body?.getReader();
            if (!reader) {
                appendMessage('실시간 응답을 지원하지 않는 브라우저입니다.', 'ai-message', 'error');
                return;
            }
            const decoder = new TextDecoder();

            function readStream() {
                reader.read().then(({ done, value }) => {
                    if (done) {
                        return;
                    }

                    const chunk = decoder.decode(value);
                    const lines = chunk.split('\n');

                    lines.forEach(line => {
                        if (line.startsWith('data: ')) {
                            const jsonData = line.substring(6);
                            try {
                                const data = JSON.parse(jsonData);

                                if (data.chunk) {
                                    if (isFirstChunk) {
                                        chatMessages.appendChild(aiMessageDiv);
                                        startTyping();
                                        isFirstChunk = false;
                                    }
                                    textBuffer += data.chunk;

                                } else if (data.a2ui) {
                                    // 글 타이핑이 끝난 뒤에 카드를 붙여 스크롤이 튀지 않게 함
                                    const waitTyping = setInterval(() => {
                                        if (textBuffer.length === 0) {
                                            clearInterval(waitTyping);
                                            renderCards(data.a2ui);
                                        }
                                    }, 100);

                                } else if (data.done) {
                                    if (typingInterval !== null) {
                                        const checkComplete = setInterval(() => {
                                            if (textBuffer.length === 0) {
                                                clearInterval(typingInterval);
                                                clearInterval(checkComplete);
                                                typingInterval = null;
                                            }
                                        }, 100);
                                    }
                                    updateRemainingCount(data.remaining);

                                } else if (data.error) {
                                    appendMessage(data.error, 'ai-message', 'error');
                                }
                            } catch (e) {
                                console.error('JSON parse error:', e);
                            }
                        }
                    });

                    readStream();
                });
            }

            readStream();

        })
        .catch(error => {
            console.error('Error:', error);
            appendMessage('에러가 발생했습니다. 다시 요청해주세요.', 'ai-message', 'error');
        });
    }

    // --- 대화 기록 로드 함수 (새로 추가) ---
    function loadChatHistory() {
        fetch('/chat/history/')
            .then(response => response.json())
            .then(data => {
                // 남은 질문 수 업데이트
                updateRemainingCount(data.remaining);

                // 기존 대화 내용 화면에 표시
                if (data.history && data.history.length > 0) {
                    data.history.forEach(conv => {
                        appendMessage(conv.question, 'user-message');
                        appendMessage(conv.answer, 'ai-message');
                    });
                }
            })
            .catch(error => console.error('Error loading history:', error));
    }

    // --- 남은 질문 수 업데이트 함수 (새로 추가) ---
    function updateRemainingCount(count) {
        const remainingDisplay = document.getElementById('remaining-questions-display');
        if (remainingDisplay && count !== undefined) {
            remainingDisplay.textContent = count;
        }
        // 상단 환영 메시지에 있는 카운터도 함께 업데이트
        const initialCounter = document.getElementById('remaining-count');
        if(initialCounter) {
            initialCounter.textContent = count;
        }
    }

    function appendMessage(text, ...classNames) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message', ...classNames);

        messageDiv.textContent = text;  // HTML로 해석하지 않음, 줄바꿈은 pre-wrap

        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // 글 답변 아래에 A2UI 카드 표시 (실패해도 글 답변은 그대로)
    async function renderCards(messages) {
        const box = document.createElement('div');
        box.className = 'a2ui-cards';
        chatMessages.appendChild(box);
        try {
            const processor = await getA2ui((surface) => {
                const el = document.createElement('a2ui-surface');
                el.surface = surface;
                box.appendChild(el);
            });
            processor?.processMessages(messages);
            // 카드가 그려진 다음 프레임에 부드럽게 내려감
            requestAnimationFrame(() => requestAnimationFrame(() =>
                chatMessages.scrollTo({ top: chatMessages.scrollHeight, behavior: 'smooth' })));
        } catch (e) {
            console.error('A2UI render error:', e);
            box.remove();
        }
    }

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
});
document.addEventListener('DOMContentLoaded', function() {
    const menuToggle = document.querySelector('.mobile-menu-toggle');
    const chatToggle = document.querySelector('.mobile-chat-toggle');
    const leftSidebar = document.querySelector('.left-sidebar');
    const rightSidebar = document.querySelector('.right-sidebar-wrapper');
    const overlay = document.querySelector('.overlay');

    // 플로팅 AI 채팅 열기/닫기 (모든 화면 크기)
    function setChat(open, focus = true) {
        rightSidebar.classList.toggle('active', open);
        chatToggle.classList.toggle('is-open', open);
        chatToggle.setAttribute('aria-expanded', String(open));
        chatToggle.setAttribute('aria-label', open ? 'AI 채팅 닫기' : 'AI 채팅 열기');
        document.body.classList.toggle('chat-open', open);
        overlay.classList.toggle('active', open || leftSidebar.classList.contains('active'));
        if (open && focus) document.getElementById('chat-input')?.focus({ preventScroll: true });
    }
    window.setChatOpen = setChat;
    // 데스크톱(1024px+)은 오른쪽 사이드 패널로 처음부터 펼침. 휴대폰은 화면을 가리므로 버튼으로 열기
    if (innerWidth >= 1024) setChat(true, false);
    document.querySelector('.chat-rail')?.addEventListener('click', () => setChat(true));

    menuToggle.addEventListener('click', () => {
        leftSidebar.classList.toggle('active');
        overlay.classList.toggle('active');
    });
    chatToggle.addEventListener('click', () => setChat(!rightSidebar.classList.contains('active')));
    document.querySelector('.chat-close')?.addEventListener('click', () => setChat(false));
    document.querySelectorAll('[data-open-chat]').forEach(b => b.addEventListener('click', () => setChat(true)));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && rightSidebar.classList.contains('active')) setChat(false); });

    overlay.addEventListener('click', () => {
        leftSidebar.classList.remove('active');
        setChat(false);
        overlay.classList.remove('active');
    });

    // 스크롤 진행 막대 + 맨 위로 버튼
    const progress = document.querySelector('.scroll-progress');
    const toTop = document.querySelector('.back-to-top');
    function onScroll() {
        const max = document.documentElement.scrollHeight - innerHeight;
        if (progress) progress.style.width = (max > 0 ? (scrollY / max) * 100 : 0) + '%';
        toTop?.classList.toggle('visible', scrollY > 600);
    }
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    toTop?.addEventListener('click', () => scrollTo({ top: 0, behavior: 'smooth' }));

    // 이메일 등 복사 버튼
    document.querySelectorAll('[data-copy]').forEach(btn => btn.addEventListener('click', async () => {
        try {
            await navigator.clipboard.writeText(btn.dataset.copy);
            btn.classList.add('copied');
            btn.setAttribute('aria-label', '복사됨');
            setTimeout(() => { btn.classList.remove('copied'); btn.setAttribute('aria-label', '이메일 복사'); }, 1500);
        } catch (e) { /* 클립보드 권한 없음: 아무것도 안 함 */ }
    }));

    // 섹션 등장 효과
    const sections = document.querySelectorAll('.content-section');
    if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver(entries => entries.forEach(en => {
            if (en.isIntersecting) { en.target.classList.add('in-view'); io.unobserve(en.target); }
        }), { threshold: 0.08 });
        sections.forEach(s => { s.classList.add('reveal'); io.observe(s); });
    }
});

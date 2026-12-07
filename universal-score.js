// ========== تابع یکپارچه ارسال امتیاز (برای همه مراحل) ==========
async function saveUniversalScore(score, stageName, extraData = {}) {
    const playerName = localStorage.getItem("playerName") || "مهمان";
    
    const payload = {
        name: playerName,
        score: score,
        stage: stageName,
        ...extraData
    };
    
    try {
        const response = await fetch('/submit-score-v2', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (result.status === 'success') {
            console.log(`✅ امتیاز ${score} برای ${stageName} ذخیره شد`);
            return true;
        } else {
            console.log(`⚠️ خطا در ذخیره: ${result.message}`);
        }
    } catch(error) {
        console.log('❌ خطای شبکه:', error);
    }
    return false;
}
#include <ch32v00x.h>
#include <debug.h>

// RVPC Kartı Buzzer Pin Tanımlamaları
// Schematic'e göre buzzer PC4 pinine bağlıdır.
#define BUZZER_PORT GPIOC
#define BUZZER_PIN GPIO_Pin_4

// Kesme Yöneticileri
void NMI_Handler(void)       __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));

// Belirli bir frekansta ve sürede bip sesi çıkarır
// freq_hz: Frekans (Hz), duration_ms: Süre (ms)
void Beep(uint16_t freq_hz, uint16_t duration_ms) {
    if (freq_hz == 0) {
        Delay_Ms(duration_ms);
        return;
    }
    
    uint32_t half_period_us = 500000 / freq_hz;
    uint32_t cycles = (uint32_t)freq_hz * duration_ms / 1000;
    
    for(uint32_t i = 0; i < cycles; i++) {
        GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, 1); // Pini YÜKSEK yap
        Delay_Us(half_period_us);
        GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, 0); // Pini DÜŞÜK yap
        Delay_Us(half_period_us);
    }
}

int main(void) {
    // 1. Sistem ve Gecikme Ayarları
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init(); // debug.h içindeki delay fonksiyonlarını başlatır
    
    // 2. GPIO Ayarları (Buzzer için)
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOC, ENABLE);
    
    GPIO_InitTypeDef cfg = {0};
    cfg.GPIO_Mode = GPIO_Mode_Out_PP;     // Push-Pull çıkış
    cfg.GPIO_Pin = BUZZER_PIN;
    cfg.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(BUZZER_PORT, &cfg);

    // Başlangıçta sessiz olması için pini düşük tut
    GPIO_WriteBit(BUZZER_PORT, BUZZER_PIN, 0);
    Delay_Ms(500); // 500ms açılış beklemesi

    // 3. Sonsuz Döngü (Melodi)
    while (1) {
        // Patern 1: İki kısa bip
        Beep(2000, 150);  // 2kHz, 150ms bip
        Delay_Ms(100);    // 100ms sessizlik
        Beep(2000, 150);  // 2kHz, 150ms bip
        Delay_Ms(1000);   // 1 saniye sessizlik
        
        // Patern 2: Değişen frekanslı bipler
        Beep(1000, 300);  // 1kHz
        Beep(1500, 300);  // 1.5kHz
        Beep(2000, 300);  // 2kHz
        Delay_Ms(1500);   // 1.5 saniye sessizlik
    }
}

void NMI_Handler(void) {}
void HardFault_Handler(void) {
    while (1) {}
}

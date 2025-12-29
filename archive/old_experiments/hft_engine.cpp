#include <iostream>
#include <vector>
#include <thread>
#include <atomic>
#include <chrono>
#include <cstring>
#include <string>
#include <iomanip> // For setprecision

// Platform-specific includes for CPU pinning
#ifdef _WIN32
#include <windows.h>
#else
#include <sched.h>
#include <pthread.h>
#endif

// --- CONFIGURATION ---
const bool LAPTOP_SAFE_MODE = true; 

const int MARKET_DATA_QUEUE_SIZE = 1024 * 1024; 
const int ORDER_QUEUE_SIZE = 1024;

// --- DATA STRUCTURES (Aligned to Cache Lines) ---
struct alignas(64) MarketUpdate {
    int symbol_id;
    double price;
    double quantity;
    long timestamp_ns;
};

struct alignas(64) OrderRequest {
    int symbol_id;
    int action; // 1 = Buy, 2 = Sell
    double price;
    double quantity;
};

// --- PORTFOLIO TRACKER ---
struct Portfolio {
    double initial_cash = 10000.0; // Start with $10,000 Sim Money
    double cash_balance = 10000.0;
    double btc_balance = 0.0;
    double total_spend = 0.0;      // Total money flowed OUT (Buying)
    
    // Calculate Total Equity (Cash + BTC Value)
    double get_equity(double current_price) {
        return cash_balance + (btc_balance * current_price);
    }
    
    // Calculate PnL
    double get_pnl(double current_price) {
        return get_equity(current_price) - initial_cash;
    }
};

// --- LOCK-FREE RING BUFFER ---
template <typename T, int Size>
class RingBuffer {
private:
    T buffer[Size];
    std::atomic<int> head{0};
    std::atomic<int> tail{0};

public:
    bool push(const T& item) {
        int current_tail = tail.load(std::memory_order_relaxed);
        int next_tail = (current_tail + 1) % Size;
        if (next_tail == head.load(std::memory_order_acquire)) return false;
        buffer[current_tail] = item;
        tail.store(next_tail, std::memory_order_release);
        return true;
    }

    bool pop(T& item) {
        int current_head = head.load(std::memory_order_relaxed);
        if (current_head == tail.load(std::memory_order_acquire)) return false;
        item = buffer[current_head];
        head.store((current_head + 1) % Size, std::memory_order_release);
        return true;
    }
};

RingBuffer<MarketUpdate, MARKET_DATA_QUEUE_SIZE> market_data_queue;
RingBuffer<OrderRequest, ORDER_QUEUE_SIZE> order_queue;

// --- UTILS: CROSS-PLATFORM CPU PINNING ---
void pin_thread_to_core(int core_id) {
#ifdef _WIN32
    HANDLE thread = GetCurrentThread();
    DWORD_PTR mask = (1ULL << core_id);
    if (SetThreadAffinityMask(thread, mask) == 0) {}
#elif defined(__linux__)
    cpu_set_t cpuset;
    CPU_ZERO(&cpuset);
    CPU_SET(core_id, &cpuset);
    pthread_setaffinity_np(pthread_self(), sizeof(cpu_set_t), &cpuset);
#endif
}

// --- THREAD 1: REAL DATA INGESTION ---
void market_data_feed() {
    pin_thread_to_core(0);
    int id;
    double price, qty;
    
    while (std::cin >> id >> price >> qty) {
        MarketUpdate update;
        update.symbol_id = id;
        update.price = price;
        update.quantity = qty;
        
        while (!market_data_queue.push(update)) {
            std::this_thread::yield(); 
        }
    }
}

// --- THREAD 2: STRATEGY ENGINE ---
void strategy_engine() {
    pin_thread_to_core(1);
    
    MarketUpdate tick;
    OrderRequest order;
    double last_price = 0.0;

    while (true) {
        if (market_data_queue.pop(tick)) {
            // SCALPING STRATEGY:
            // Buy if drops $5, Sell if rises $5
            if (last_price != 0.0) {
                if (tick.price > last_price + 5.0) {
                    order = {tick.symbol_id, 2, tick.price, 0.001}; // SELL
                    order_queue.push(order);
                }
                else if (tick.price < last_price - 5.0) {
                    order = {tick.symbol_id, 1, tick.price, 0.001}; // BUY
                    order_queue.push(order);
                }
            }
            last_price = tick.price;
        } else {
            if (LAPTOP_SAFE_MODE) std::this_thread::sleep_for(std::chrono::microseconds(1)); 
        }
    }
}

// --- THREAD 3: EXECUTION GATEWAY (With PnL Tracker) ---
void execution_gateway() {
    pin_thread_to_core(2); 
    
    OrderRequest req;
    Portfolio my_portfolio;

    // ANSI Colors for output
    const std::string GREEN = "\033[32m";
    const std::string RED = "\033[31m";
    const std::string RESET = "\033[0m";

    while (true) {
        if (order_queue.pop(req)) {
            double trade_value = req.price * req.quantity;

            // Update Portfolio State
            if (req.action == 1) { // BUY
                my_portfolio.cash_balance -= trade_value;
                my_portfolio.btc_balance += req.quantity;
                my_portfolio.total_spend += trade_value;
            } else { // SELL
                my_portfolio.cash_balance += trade_value;
                my_portfolio.btc_balance -= req.quantity;
            }

            // Calculate Metrics
            double pnl = my_portfolio.get_pnl(req.price);
            std::string pnl_color = (pnl >= 0) ? GREEN : RED;
            std::string side = (req.action == 1) ? "BUY " : "SELL";

            // Print Dashboard Row
            std::cerr << std::fixed << std::setprecision(2);
            std::cerr << ">>> " << side << " " << req.quantity << " BTC @ " << req.price 
                      << " | Spend: $" << my_portfolio.total_spend
                      << " | Holdings: " << std::setprecision(4) << my_portfolio.btc_balance << " BTC"
                      << " | PnL: " << pnl_color << "$" << std::setprecision(2) << pnl << RESET << "\n";

        } else {
             if (LAPTOP_SAFE_MODE) std::this_thread::sleep_for(std::chrono::microseconds(1));
        }
    }
}

int main() {
    std::cerr << "Starting HFT Engine with Portfolio Tracker...\n";
    std::cerr << "Initial Cash: $10,000.00\n";
    std::cerr << "Listening on Stdin...\n";

    std::thread t1(market_data_feed);
    std::thread t2(strategy_engine);
    std::thread t3(execution_gateway);

    t1.join();
    t2.join();
    t3.join();

    return 0;
}
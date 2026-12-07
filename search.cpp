#include <algorithm>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

class Search {
    int first;
    int second;
    int cutoff;
    int period_cap;
    std::uint64_t budget;
    std::uint64_t nodes = 0;
    std::vector<int> word{0, 1};
    std::vector<int> longest = word;

    bool ends_in_square(int stride) const {
        const int end = static_cast<int>(word.size()) - 1;
        if (end % stride != 0) {
            return false;
        }
        const int periods = std::min(period_cap, (end / stride + 1) / 2);
        for (int period = 1; period <= periods; ++period) {
            int offset = 0;
            while (offset < period &&
                   word[end - stride * offset] == word[end - stride * (period + offset)]) {
                ++offset;
            }
            if (offset == period) {
                return true;
            }
        }
        return false;
    }

    std::string visit() {
        if (word.size() == static_cast<std::size_t>(cutoff)) {
            return "prefix_found";
        }
        for (int letter = 0; letter < 3; ++letter) {
            if (nodes == budget) {
                return "budget_reached";
            }
            ++nodes;
            word.push_back(letter);
            if (!ends_in_square(1) && !ends_in_square(first) && !ends_in_square(second)) {
                if (word.size() > longest.size()) {
                    longest = word;
                }
                const std::string result = visit();
                if (result != "exhausted") {
                    return result;
                }
            }
            word.pop_back();
        }
        return "exhausted";
    }

public:
    Search(int p, int q, int length, int cap, std::uint64_t limit)
        : first(p), second(q), cutoff(length), period_cap(cap), budget(limit) {
        if (p < 2 || q < 2 || length < 2 || length > 8192 || cap < 1 || limit < 1) {
            throw std::invalid_argument("Invalid strides, cutoff, period cap or budget");
        }
    }

    void run() {
        const std::string result = visit();
        std::cout << "{\"status\":\"" << result << "\",\"nodes\":" << nodes
                  << ",\"longest\":\"" ;
        for (const int letter : longest) {
            std::cout << letter;
        }
        std::cout << "\"}";
    }
};

int main(int argc, char** argv) {
    if (argc != 6) {
        std::cerr << "Usage: search p q cutoff period_cap node_budget\n";
        return 2;
    }
    try {
        Search(std::stoi(argv[1]), std::stoi(argv[2]), std::stoi(argv[3]),
               std::stoi(argv[4]), std::stoull(argv[5])).run();
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}

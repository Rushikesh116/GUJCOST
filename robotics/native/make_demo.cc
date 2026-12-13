// Deterministic synthetic multi-depth scene: a functional smoke test, not an
// accuracy benchmark or evidence of performance on a real camera.
#include <opencv2/opencv.hpp>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <random>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const std::filesystem::path root(argv[1]);
    std::filesystem::create_directories(root / "rgb");
    struct Patch { double x, y, z; cv::Mat texture; };
    std::vector<Patch> patches;
    std::mt19937 rng(42);
    std::uniform_real_distribution<double> depth(3.0, 8.0);
    for (int y = -5; y <= 5; ++y) for (int x = -7; x <= 7; ++x) {
        const double z = depth(rng);
        cv::Mat small(12, 12, CV_8U);
        for (int r = 0; r < small.rows; ++r) for (int c = 0; c < small.cols; ++c)
            small.at<uchar>(r, c) = (rng() % 2) ? 230 : 25;
        cv::Mat texture;
        cv::resize(small, texture, {60, 60}, 0, 0, cv::INTER_NEAREST);
        patches.push_back({x * .072 * z, y * .069 * z, z, texture});
    }
    std::sort(patches.begin(), patches.end(), [](const Patch& a, const Patch& b) { return a.z > b.z; });
    std::ofstream listing(root / "rgb.txt");
    listing << "# Synthetic multi-depth camera sequence\n# Not a real-world benchmark\n# timestamp filename\n";
    for (int i = 0; i < 180; ++i) {
        const double cameraX = -.35 + .7 * i / 179.0;
        const double cameraY = .025 * std::sin(i / 40.0);
        cv::Mat frame(480, 640, CV_8U, cv::Scalar(105));
        for (const auto& p : patches) {
            const int side = std::max(4, (int)std::round(500 * .32 / p.z));
            const int u = (int)std::round(500 * (p.x - cameraX) / p.z + 320) - side / 2;
            const int v = (int)std::round(500 * (p.y - cameraY) / p.z + 240) - side / 2;
            const cv::Rect whole(u, v, side, side);
            const cv::Rect visible = whole & cv::Rect(0, 0, 640, 480);
            if (visible.empty()) continue;
            cv::Mat texture;
            cv::resize(p.texture, texture, {side, side}, 0, 0, cv::INTER_LINEAR);
            texture(cv::Rect(visible.x-u, visible.y-v, visible.width, visible.height)).copyTo(frame(visible));
        }
        std::ostringstream name;
        name << "rgb/" << std::setfill('0') << std::setw(4) << i << ".png";
        cv::imwrite((root / name.str()).string(), frame);
        listing << std::fixed << std::setprecision(6) << i / 30.0 << ' ' << name.str() << '\n';
    }
}

// Local ORB-SLAM3 frontend. OpenCV windows run on macOS's main thread.
#include <System.h>
#include <MapPoint.h>
#include <opencv2/opencv.hpp>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <thread>

int main(int argc, char** argv) {
    if (argc < 6 || argc > 7) {
        std::cerr << "Usage: shravan_slam VOCAB SETTINGS SOURCE OUTPUT_DIR MODE [--headless]\n"
                     "MODE is video, camera, or sequence (TUM rgb.txt format).\n";
        return 2;
    }
    const std::string mode = argv[5];
    const bool headless = argc == 7 && std::string(argv[6]) == "--headless";
    if (mode != "video" && mode != "camera" && mode != "sequence") return 2;
    if (argc == 7 && !headless) return 2;
    try {
        std::filesystem::create_directories(argv[4]);
        cv::FileStorage settings(argv[2], cv::FileStorage::READ);
        if (!settings.isOpened()) throw std::runtime_error("Cannot open camera settings");
        const int width = (int)settings["Camera.width"];
        const int height = (int)settings["Camera.height"];
        double fps = (double)settings["Camera.fps"];
        if (width <= 0 || height <= 0 || fps <= 0) throw std::runtime_error("Invalid camera dimensions/fps");
        cv::VideoCapture capture;
        std::vector<std::pair<double, std::string>> frames;
        if (mode == "sequence") {
            std::ifstream listing(std::filesystem::path(argv[3]) / "rgb.txt");
            if (!listing) throw std::runtime_error("Sequence needs rgb.txt");
            std::string line;
            while (std::getline(listing, line)) {
                std::istringstream row(line);
                double time; std::string path;
                if (row >> time >> path) frames.emplace_back(time, path);
            }
            if (frames.empty()) throw std::runtime_error("No frames in sequence");
        } else {
            if (mode == "camera") {
                capture.open(std::stoi(argv[3]), cv::CAP_AVFOUNDATION);
                capture.set(cv::CAP_PROP_FRAME_WIDTH, width);
                capture.set(cv::CAP_PROP_FRAME_HEIGHT, height);
                capture.set(cv::CAP_PROP_FPS, fps);
            } else {
                capture.open(argv[3]);
                const double actualFps = capture.get(cv::CAP_PROP_FPS);
                if (actualFps > 0) fps = actualFps;
            }
            if (!capture.isOpened()) throw std::runtime_error("Cannot open video/camera; check path or macOS camera permission");
        }
        // Pangolin's background viewer is disabled; preview is on this main thread.
        ORB_SLAM3::System slam(argv[1], argv[2], ORB_SLAM3::System::MONOCULAR, false);
        const auto start = std::chrono::steady_clock::now();
        std::ofstream stats(std::filesystem::path(argv[4]) / "tracking.csv");
        stats << "frame,timestamp,state,tracked_points,processing_ms\n";
        int trackedFrames = 0, count = 0;
        for (size_t index = 0;; ++index) {
            cv::Mat image;
            double timestamp;
            if (mode == "sequence") {
                if (index >= frames.size()) break;
                image = cv::imread((std::filesystem::path(argv[3]) / frames[index].second).string());
                timestamp = frames[index].first;
            } else {
                if (!capture.read(image)) break;
                timestamp = mode == "camera" ? std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count() : index / fps;
            }
            if (image.empty()) throw std::runtime_error("Empty/unreadable input frame");
            if (image.cols != width || image.rows != height)
                throw std::runtime_error("Image resolution differs from camera calibration; use matching settings");
            const auto before = std::chrono::steady_clock::now();
            slam.TrackMonocular(image, timestamp);
            const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - before).count();
            const int state = slam.GetTrackingState();
            const auto points = slam.GetTrackedMapPoints();
            int valid = 0;
            for (auto* point : points) if (point && !point->isBad()) ++valid;
            if (state == 2) ++trackedFrames;
            stats << index << ',' << timestamp << ',' << state << ',' << valid << ',' << ms << '\n';
            ++count;
            if (index % 30 == 0) std::cout << "Frame " << index << ": state=" << state << " points=" << valid << " time_ms=" << ms << std::endl;
            if (!headless) {
                const auto keys = slam.GetTrackedKeyPointsUn();
                for (size_t k = 0; k < keys.size() && k < points.size(); ++k)
                    if (points[k] && !points[k]->isBad()) cv::circle(image, keys[k].pt, 2, {0, 220, 0}, -1);
                cv::putText(image, "state=" + std::to_string(state) + " points=" + std::to_string(valid) + " | Q to stop", {15, 25}, cv::FONT_HERSHEY_SIMPLEX, .55, {0, 220, 0}, 1);
                cv::imshow("SHRAVAN - camera SLAM", image);
                const int key = cv::waitKey(mode == "camera" ? 1 : std::max(1, (int)(1000.0/fps-ms)));
                if (key == 'q' || key == 'Q' || key == 27) break;
            }
        }
        slam.Shutdown();
        if (!slam.SaveSparseMapPLY((std::filesystem::path(argv[4]) / "map.ply").string()))
            throw std::runtime_error("Could not finish map export");
        slam.SaveKeyFrameTrajectoryTUM((std::filesystem::path(argv[4]) / "keyframes.txt").string());
        if (!headless) cv::destroyAllWindows();
        std::cout << "Processed " << count << " frames; tracking succeeded on " << trackedFrames << ". Output: " << argv[4] << std::endl;
        return trackedFrames > 0 ? 0 : 3;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << std::endl;
        return 1;
    }
}

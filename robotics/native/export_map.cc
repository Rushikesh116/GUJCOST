#include <System.h>
#include <Atlas.h>
#include <Map.h>
#include <MapPoint.h>
#include <LocalMapping.h>
#include <LoopClosing.h>
#include <chrono>
#include <thread>
#include <fstream>

// Call after Shutdown(). Export the largest map; separate maps have separate
// coordinate frames and cannot safely be concatenated without alignment.
bool ORB_SLAM3::System::SaveSparseMapPLY(const std::string& filename) {
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(30);
    while (!mpLocalMapper->isFinished() || !mpLoopCloser->isFinished() || mpLoopCloser->isRunningGBA()) {
        if (std::chrono::steady_clock::now() > deadline) return false;
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    Map* largest = nullptr;
    for (auto* map : mpAtlas->GetAllMaps())
        if (!largest || map->MapPointsInMap() > largest->MapPointsInMap()) largest = map;
    std::vector<Eigen::Vector3f> positions;
    if (largest) for (auto* point : largest->GetAllMapPoints())
        if (point && !point->isBad()) {
            auto position = point->GetWorldPos();
            if (position.allFinite()) positions.push_back(position);
        }
    std::ofstream out(filename);
    out << "ply\nformat ascii 1.0\ncomment Monocular arbitrary scale; largest map only\nelement vertex " << positions.size()
        << "\nproperty float x\nproperty float y\nproperty float z\nend_header\n";
    for (const auto& position : positions) out << position.x() << ' ' << position.y() << ' ' << position.z() << '\n';
    std::cout << "Exported " << positions.size() << " sparse map points" << std::endl;
    return out.good();
}

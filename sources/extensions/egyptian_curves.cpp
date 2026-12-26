// Quadratic fitting for the Sora Egyptian build. Coordinates are in font units.
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstdint>
#include <vector>
using namespace std;
using P = complex<double>;
struct State {
    double cost = 1e20;
    int start;
    P control{};
    bool quad;
};
double dot(P a, P b) { return a.real() * b.real() + a.imag() * b.imag(); }
bool fit(const P *p, const double *s, int n, double tol, bool quad, P &ctrl, double &err) {
    P a = p[0], b = p[n], d = b - a;
    double l = s[n] - s[0], c = abs(d);
    // Reject folds before fitting a single line or quadratic.
    if (c + 2 * tol < l * (quad ? .55 : .94))
        return false;
    if (c < 1e-6)
        return false;
    if (!quad) {
        double r = norm(d), t = 0;
        err = 0;
        for (int i = 1; i < n; i++) {
            double u = clamp(dot(p[i] - a, d) / r, t, 1.0);
            double e = norm(p[i] - (a + d * u));
            if (e > tol * tol)
                return false;
            t = u;
            err = max(e, err);
        }
        return true;
    }
    // Start with a chord-length parameterization and solve the least-squares
    // control point. Project samples onto the fitted curve and refit twice.
    double ts[37] = {};
    P sum = 0;
    double den = 0;
    for (int i = 1; i < n; i++) {
        double t = ts[i] = (s[i] - s[0]) / l, h = 2 * t * (1 - t);
        sum += h * (p[i] - a * (1 - t) * (1 - t) - b * t * t);
        den += h * h;
    }
    if (den < .0001)
        return false;
    ctrl = sum / den;
    for (int k = 0; k < 3; k++) {
        sum = 0;
        den = err = 0;
        for (int i = 1; i < n; i++) {
            double t = ts[i];
            P v = a * (1 - t) * (1 - t) + ctrl * (2 * t * (1 - t)) + b * (t * t);
            P deriv = 2.0 * ((ctrl - a) * (1 - t) + (b - ctrl) * t);
            t = ts[i] = clamp(t + dot(p[i] - v, deriv) / max(.1, norm(deriv)), ts[i - 1], 1.);
            double h = 2 * t * (1 - t);
            P q = p[i] - a * (1 - t) * (1 - t) - b * t * t;
            double e = norm(q - ctrl * h);
            err = max(err, e);
            if (e > tol * tol * 6.25)
                return false;
            sum += h * q;
            den += h * h;
        }
        if (err <= tol * tol) {
            // A fitted curve can pass through every sample yet bow out by
            // hundreds of units along a straight bar. Bound its departure
            // from each chord, including the closing edge of the contour.
            ts[n] = 1;
            const double sagitta = abs(2.0 * ctrl - a - b) * .25;
            for (int i = 1; i <= n; ++i) {
                double step = ts[i] - ts[i - 1];
                if (sagitta * step * step > tol)
                    return false;
            }
            return true;
        }
        if (den < .0001)
            return false;
        ctrl = sum / den;
    }
    return false;
}
// Return the number of stored points. Zero asks the caller to keep the
// original contour. Both output buffers have room for count points.
extern "C" int reduceq(const double *xy, const unsigned char *flags, int count, double tol,
                       double *out, unsigned char *on) {
    // Sample at real and implied joins and at each quadratic midpoint.
    vector<P> p;
    vector<P> ps;
    for (int i = 0; i < count; ++i)
        ps.emplace_back(xy[2 * i], xy[2 * i + 1]);
    for (int i = 0; i < count; i++) {
        int j = (i + 1) % count;
        if (flags[i] & 1)
            p.push_back(ps[i]);
        else {
            int k = (i + count - 1) % count;
            P a = (flags[k] & 1) ? ps[k] : (ps[k] + ps[i]) * .5;
            P b = (flags[j] & 1) ? ps[j] : (ps[j] + ps[i]) * .5;
            if (!(flags[k] & 1))
                p.push_back(a);
            p.push_back(a * .25 + ps[i] * .5 + b * .25);
        }
    }
    if (p.size() < 3)
        return 0;
    int n = p.size();
    p.push_back(p.front());
    vector<double> s(n + 1);
    for (int i = 1; i <= n; i++)
        s[i] = s[i - 1] + abs(p[i] - p[i - 1]);
    // Dynamic programming. Minimize points first, preferring lower error
    // for paths of similar length. Limit each search to 36 sample intervals.
    vector<State> best(n + 1);
    best[0].cost = 0;
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j <= min(n, i + 36); j++) {
            if (best[i].cost + 1 >= best[j].cost)
                continue;
            P q;
            double err;
            bool quad = !fit(&p[i], &s[i], j - i, tol, false, q, err);
            if (quad &&
                (best[i].cost + 2 >= best[j].cost || !fit(&p[i], &s[i], j - i, tol, true, q, err)))
                continue;
            double cost = best[i].cost + 1 + quad + .22 * err / (tol * tol);
            if (cost < best[j].cost)
                best[j] = {cost, i, q, quad};
        }
    }
    if (best[n].cost >= 1e19)
        return 0;
    vector<pair<P, bool>> seq;
    for (int i = n; i > 0;) {
        if (best[i].quad)
            seq.emplace_back(best[i].control, false);
        i = best[i].start;
        seq.emplace_back(p[i], true);
    }
    reverse(seq.begin(), seq.end());
    if (seq.size() >= count || seq.size() < 3)
        return 0;
    // TrueType can imply an on-curve join between two off-curve points.
    int m = 0;
    for (int i = 0; i < int(seq.size()); i++) {
        auto [v, line] = seq[i];
        auto [a, l] = seq[(i + seq.size() - 1) % seq.size()];
        auto [b, r] = seq[(i + 1) % seq.size()];
        if (line && !l && !r && abs((a + b) * .5 - v) <= tol * .85)
            continue;
        on[m] = line;
        out[2 * m] = round(v.real());
        out[2 * m + 1] = round(v.imag());
        m++;
    }
    return m >= 3 ? m : 0;
}

using Point = std::complex<double>;
static Point direction(Point p) { return p / std::max(.1, std::abs(p)); }

static double interpolate(double q, double a, double b, double u, double v) {
    if (a == b)
        return u == v ? u : 0.;
    return u + std::clamp((q - a) / (b - a), 0., 1.) * (v - u);
}

// Choose the same explicit points for both weight tuples. The remaining points
// are inferred independently per axis by the rasterizer's IUP interpolation.
extern "C" void touches(const double *thin, const double *regular, const double *bold,
                        const unsigned char *flags, int n, double tolerance, unsigned char *keep) {
    auto point = [](const double *coords, int i) {
        return Point(coords[2 * i], coords[2 * i + 1]);
    };
    struct Node {
        Point position, tangent, delta[2];
        double penalty, limit;
    };
    std::vector<Node> nodes;
    nodes.reserve(2 * n + 1);
    int start = 0;
    double largest = -1;
    for (int i = 0; i < n; i++) {
        Point p = point(regular, i), light = point(thin, i), heavy = point(bold, i);
        Point a = direction(p - point(regular, (i + n - 1) % n));
        Point b = direction(point(regular, (i + 1) % n) - p);
        // Movement along a smooth contour matters less than motion across it.
        // A quadratic control point contributes at most half of its displacement.
        bool on = (flags[i] & 1) != 0;
        double turn = 1. - std::clamp(dot(a, b), 0., 1.);
        double penalty = on ? std::max(.09, turn * turn) : .09;
        double limit = tolerance * (on ? 1. : 1.5);
        Point tangent = (std::abs(a + b) < .1) ? Point(1., 0.) : direction(a + b);
        nodes.push_back({p, tangent, {light - p, heavy - p}, penalty, limit * limit});
        // Open the cyclic contour at a strongly constrained point.
        double priority = penalty * (1 + std::abs(heavy - light));
        if (priority > largest) {
            start = i;
            largest = priority;
        }
    }
    for (int i = 0; i <= start; i++)
        nodes.push_back(nodes[i]);
    auto fit = [&](int i, int j) {
        const auto &a = nodes[i], &b = nodes[j];
        for (int k = i + 1; k < j; k++) {
            const auto &m = nodes[k];
            for (int w = 0; w < 2; w++) {
                Point delta(interpolate(m.position.real(), a.position.real(), b.position.real(),
                                        a.delta[w].real(), b.delta[w].real()),
                            interpolate(m.position.imag(), a.position.imag(), b.position.imag(),
                                        a.delta[w].imag(), b.delta[w].imag()));
                Point diff = delta - m.delta[w];
                double along = dot(diff, m.tangent);
                if (std::norm(diff) - (1. - m.penalty) * along * along > m.limit)
                    return false;
            }
        }
        return true;
    };
    // A shortest path from one occurrence of the start point to the next.
    std::vector<int> cost(n + start + 1), prev(n + start + 1);
    for (int j = start + 1; j <= start + n; j++) {
        cost[j] = cost[j - 1] + 1;
        prev[j] = j - 1;
        for (int i = j - 2; i >= std::max(start, j - 14); i--) {
            if (cost[i] + 1 < cost[j] && fit(i, j)) {
                cost[j] = cost[i] + 1;
                prev[j] = i;
            }
        }
    }
    std::fill_n(keep, n, 0);
    for (int j = start + n; j > start; j = prev[j])
        keep[j % n] = 1;
}

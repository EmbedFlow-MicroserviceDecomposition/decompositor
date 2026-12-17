package com.microservices.mono;

import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RestController;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.stream.Collectors;

@RestController
public class RouteController {

    @RequestMapping(path = "/route/route", method = RequestMethod.GET)
    public List<String> getRoute() {
        Point[] input = getRandomPoints(10000);
        ArrayList<Point> route = findRoute(input);
        return route.stream().map(x -> x.getName()).collect(Collectors.toList());
    }

    private Point[] getRandomPoints(int count) {
        Random random = new Random();
        Point[] points = new Point[count];
        for (int i = 0; i < count; i++)
            points[i] = new Point("Loc" + i, (double) random.nextInt(90), (double) random.nextInt(180));
        return points;
    }

    private static ArrayList<Point> findRoute(Point[] points) {
        Random random = new Random();
        int startIndex = random.nextInt(points.length);
        Point currentPoint = points[startIndex];
        ArrayList<Point> route = new ArrayList<>(10000);
        route.add(currentPoint);
        int numberOfVisited = 1;
        boolean[] visitedPoints = new boolean[points.length];
        visitedPoints[startIndex] = true;

        Point nextPoint = null;
        while (numberOfVisited < points.length) {
            double minCost = Double.POSITIVE_INFINITY;
            int currentIndex = -1;
            for (int i = 0; i < points.length; i++) {
                if (visitedPoints[i]) continue;
                double tmpCost = euclidean(currentPoint, points[i]);
                if (tmpCost >= minCost) continue;
                minCost = tmpCost;
                nextPoint = points[i];
                currentIndex = i;
            }
            route.add(nextPoint);
            visitedPoints[currentIndex] = true;
            numberOfVisited++;
            currentPoint = nextPoint;
        }
        return route;
    }

    public static double euclidean(Point p1, Point p2) {
        return Math.sqrt((p1.getLat() - p2.getLat()) * (p1.getLat() - p2.getLat())
                + (p1.getLon() - p2.getLon()) * (p1.getLon() - p2.getLon()));
    }
}
